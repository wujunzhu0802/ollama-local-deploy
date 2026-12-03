"""Multi-connection ranged downloader (no proxy), writes directly to one file.

Usage: python parallel_download.py <url> <output> <parts> [total_bytes]
"""
import os
import sys
import threading
import time
import urllib.request

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
opener.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)")]
file_lock = threading.Lock()
progress = {}


def get_size(url):
    req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
    with opener.open(req, timeout=45) as r:
        cr = r.headers.get("Content-Range")
        cd = r.headers.get("Content-Length")
        if cr and "/" in cr:
            return int(cr.split("/")[-1])
        if r.status == 200 and cd:
            return int(cd)
        raise RuntimeError("cannot determine size: " + str(cr))


def worker(url, path, start, end, idx, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (start, end)})
            with opener.open(req, timeout=90) as r:
                if r.status not in (200, 206):
                    raise RuntimeError("status %s" % r.status)
                pos = start
                while True:
                    chunk = r.read(262144)
                    if not chunk:
                        break
                    with file_lock:
                        with open(path, "r+b") as f:
                            f.seek(pos)
                            f.write(chunk)
                    pos += len(chunk)
                    progress[idx] = pos - start
            return
        except Exception as e:
            print("part", idx, "retry", attempt + 1, repr(e), flush=True)
            time.sleep(2)
    raise RuntimeError("part %d failed" % idx)


def main():
    url, out = sys.argv[1], sys.argv[2]
    parts = int(sys.argv[3])
    total = int(sys.argv[4]) if len(sys.argv) > 4 else get_size(url)
    print("total bytes", total, "parts", parts, flush=True)
    with open(out, "wb") as f:
        f.truncate(total)
    step = total // parts
    ranges = []
    for i in range(parts):
        s = i * step
        e = total - 1 if i == parts - 1 else (s + step - 1)
        ranges.append((s, e))
    threads = []
    for i, (s, e) in enumerate(ranges):
        t = threading.Thread(target=worker, args=(url, out, s, e, i), daemon=True)
        t.start()
        threads.append(t)
    t0 = time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(10)
        done = sum(progress.values())
        print("progress %.1f MB / %.1f MB  %.0f KB/s" % (
            done / 1048576, total / 1048576, done / 1024 / max(time.time() - t0, 1)), flush=True)
    for t in threads:
        t.join()
    print("finished, size", os.path.getsize(out), flush=True)


if __name__ == "__main__":
    main()
