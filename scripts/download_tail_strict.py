"""Strict parallel download of one byte range: every part must complete fully."""
import os
import sys
import threading
import time
import urllib.request

URL = sys.argv[1]
START = int(sys.argv[2])
END = int(sys.argv[3])  # inclusive, absolute file offset
OUT = sys.argv[4]
PARTS = 16

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
opener.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)")]
total = END - START + 1
lock = threading.Lock()
done = {}
written = {}


def part(idx, s, e):
    expected = e - s + 1
    for attempt in range(6):
        got = 0
        try:
            req = urllib.request.Request(URL, headers={"Range": "bytes=%d-%d" % (s, e)})
            with opener.open(req, timeout=90) as r:
                if r.status != 206:
                    raise RuntimeError("status %s" % r.status)
                while True:
                    chunk = r.read(131072)
                    if not chunk:
                        break
                    with lock:
                        with open(OUT, "r+b") as f:
                            f.seek((s - START) + got)
                            f.write(chunk)
                    got += len(chunk)
                    written[idx] = got
            if got == expected:
                done[idx] = True
                print("part %d OK %d bytes" % (idx, got), flush=True)
                return
            raise RuntimeError("short read %d/%d" % (got, expected))
        except Exception as exc:
            print("part %d attempt %d: %r" % (idx, attempt + 1, exc), flush=True)
            time.sleep(2)
    raise RuntimeError("part %d failed" % idx)


def main():
    with open(OUT, "wb") as f:
        f.truncate(total)
    step = total // PARTS
    threads = []
    for i in range(PARTS):
        s = START + i * step
        e = END if i == PARTS - 1 else min(s + step - 1, END)
        t = threading.Thread(target=part, args=(i, s, e), daemon=True)
        t.start()
        threads.append(t)
    t0 = time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(5)
        print("progress %d/%d parts, %.1f/%.1f MB, %.0f KB/s" % (
            len(done), PARTS, sum(written.values()) / 1048576,
            total / 1048576, sum(written.values()) / 1024 / max(time.time() - t0, 1)), flush=True)
    for t in threads:
        t.join()
    if len(done) != PARTS or os.path.getsize(OUT) != total:
        raise RuntimeError("incomplete download")
    print("COMPLETE", os.path.getsize(OUT), flush=True)


if __name__ == "__main__":
    main()
