"""Re-download only the missing (all-zero) ranges of a blob, then verify sha256."""
import hashlib
import os
import sys
import threading
import time
import urllib.request

PATH = sys.argv[1]
DIGEST = sys.argv[2]
URL = sys.argv[3]
MB = 1048576
RANGES = [(2171 * MB, 2212 * MB), (2237 * MB, 2370 * MB)]
SIZE = os.path.getsize(PATH)
PARTS_PER_RANGE = 8

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
opener.addheaders = [("User-Agent", "ollama/0.40.19")]
lock = threading.Lock()
done = set()


def fetch(start, end, idx):
    expected = end - start
    for attempt in range(6):
        got = 0
        try:
            req = urllib.request.Request(URL, headers={"Range": "bytes=%d-%d" % (start, end - 1)})
            with opener.open(req, timeout=120) as r:
                while True:
                    chunk = r.read(262144)
                    if not chunk:
                        break
                    with lock:
                        with open(PATH, "r+b") as f:
                            f.seek(start + got)
                            f.write(chunk)
                    got += len(chunk)
            if got == expected:
                done.add(idx)
                print("patch %d OK %d bytes" % (idx, got), flush=True)
                return
            raise RuntimeError("short %d/%d" % (got, expected))
        except Exception as e:
            print("patch %d attempt %d: %r" % (idx, attempt + 1, e), flush=True)
            time.sleep(2)
    raise RuntimeError("patch %d failed" % idx)


def main():
    tasks = []
    idx = 0
    for a, b in RANGES:
        a, b = max(0, a), min(SIZE, b)
        step = (b - a) // PARTS_PER_RANGE
        for i in range(PARTS_PER_RANGE):
            s = a + i * step
            e = b if i == PARTS_PER_RANGE - 1 else s + step
            tasks.append((s, e, idx))
            idx += 1
    threads = [threading.Thread(target=fetch, args=t, daemon=True) for t in tasks]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("patched parts", len(done), "/", len(tasks), flush=True)
    if len(done) != len(tasks):
        raise RuntimeError("some patches failed")
    h = hashlib.sha256()
    with open(PATH, "rb") as f:
        while True:
            c = f.read(8 * MB)
            if not c:
                break
            h.update(c)
    ok = h.hexdigest() == DIGEST.split(":")[1]
    print("sha256", h.hexdigest(), "MATCH", ok, flush=True)
    if not ok:
        raise RuntimeError("blob still invalid")


if __name__ == "__main__":
    main()
