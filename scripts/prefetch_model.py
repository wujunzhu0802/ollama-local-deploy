"""Pre-fetch Ollama blob layers with multi-connection ranged downloads (no proxy)."""
import hashlib
import json
import os
import sys
import threading
import time
import urllib.request

BASE = "https://registry.ollama.ai/v2/library/qwen3.5/blobs/"
HOME = os.path.expanduser("~")
BLOBS = os.path.join(HOME, ".ollama", "models", "blobs")
os.makedirs(BLOBS, exist_ok=True)

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
opener.addheaders = [("User-Agent", "ollama/0.40.19"), ("Accept", "application/octet-stream")]
lock = threading.Lock()
progress = {}


def fetch_range(url, path, start, end, idx, retries=5):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (start, end)})
            with opener.open(req, timeout=120) as r:
                if r.status not in (200, 206):
                    raise RuntimeError("status %s" % r.status)
                pos = start
                while True:
                    chunk = r.read(262144)
                    if not chunk:
                        break
                    with lock:
                        with open(path, "r+b") as f:
                            f.seek(pos)
                            f.write(chunk)
                    pos += len(chunk)
                    progress[idx] = progress.get(idx, 0) + len(chunk)
            return
        except Exception as e:
            print("part", idx, "attempt", attempt + 1, repr(e), flush=True)
            time.sleep(3)
    raise RuntimeError("part %d failed" % idx)


def sha256_ok(path, digest):
    expected = digest.split(":")[1]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1048576)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest() == expected


def download_layer(digest, size, parts):
    name = digest.replace(":", "-")
    path = os.path.join(BLOBS, name)
    if os.path.exists(path) and os.path.getsize(path) == size:
        print("checking", name, flush=True)
        if sha256_ok(path, digest):
            print("already complete", name, size, flush=True)
            return
        print("incomplete, re-downloading", name, flush=True)
    with open(path, "wb") as f:
        f.truncate(size)
    url = BASE + digest
    step = max(1, size // parts)
    ranges = []
    for i in range(parts):
        s = i * step
        e = size - 1 if i == parts - 1 else min(s + step - 1, size - 1)
        if s <= e:
            ranges.append((s, e))
    threads = []
    for i, (s, e) in enumerate(ranges):
        t = threading.Thread(target=fetch_range, args=(url, path, s, e, i), daemon=True)
        t.start()
        threads.append(t)
    t0 = time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(15)
        done = sum(progress.values())
        print("  %s %.0f/%.0f MB  %.0f KB/s" % (
            name[:18], done / 1048576, size / 1048576,
            done / 1024 / max(time.time() - t0, 1)), flush=True)
    for t in threads:
        t.join()
    print("done", name, os.path.getsize(path), flush=True)
    progress.clear()


def main():
    manifest = sys.argv[1]
    d = json.load(open(manifest, "r", encoding="utf-8"))
    layers = [d["config"]] + d["layers"]
    layers.sort(key=lambda x: -x["size"])
    for layer in layers:
        n = 16 if layer["size"] > 100 * 1048576 else (4 if layer["size"] > 10 * 1048576 else 1)
        download_layer(layer["digest"], layer["size"], n)
    print("ALL BLOBS READY", flush=True)


if __name__ == "__main__":
    main()
