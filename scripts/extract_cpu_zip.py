"""Extract the CPU-only part of the big Ollama Windows zip without downloading all 1.6 GB.

The CUDA blobs sit at the front of the archive; everything needed for CPU inference
(the CLI + ggml CPU runners) sits in a contiguous tail. We fetch only that tail
with parallel range requests, then build a virtual sparse zip view for zipfile.
"""
import io
import os
import sys
import threading
import time
import zipfile

from remote_zip import RangeReader, opener

URL = sys.argv[1]
SIZE = int(sys.argv[2])
OUTDIR = sys.argv[3]
TAIL = sys.argv[4]
PARTS = 16

lock = threading.Lock()
progress = {}


class PartialZip(io.RawIOBase):
    def __init__(self, path, offset, total):
        self.f = open(path, "rb")
        self.offset = offset
        self.total = total
        self.pos = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        if whence == 0:
            self.pos = offset
        elif whence == 1:
            self.pos += offset
        elif whence == 2:
            self.pos = self.total + offset
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.total - self.pos
        if n == 0 or self.pos >= self.total:
            return b""
        n = min(n, self.total - self.pos)
        if self.pos < self.offset:
            n = min(n, self.offset - self.pos)
            self.pos += n
            return b"\0" * n
        self.f.seek(self.pos - self.offset)
        data = self.f.read(n)
        self.pos += len(data)
        return data


def fetch_range(url, start, end, idx, tail_path, base, retries=5):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (start, end)})
            with opener.open(req, timeout=180) as r:
                pos = start
                while True:
                    chunk = r.read(262144)
                    if not chunk:
                        break
                    with lock:
                        with open(tail_path, "r+b") as f:
                            f.seek(pos - base)
                            f.write(chunk)
                    pos += len(chunk)
                    progress[idx] = pos - start
            return
        except Exception as e:
            print("tail part", idx, "retry", attempt + 1, repr(e), flush=True)
            time.sleep(3)
    raise RuntimeError("tail part %d failed" % idx)


def main():
    z = zipfile.ZipFile(RangeReader(URL, SIZE))
    # CPU runners + ollama.exe form one contiguous block at the end of the archive;
    # a few tiny license files live at the very beginning and are intentionally skipped.
    wanted = [i for i in z.infolist()
              if not i.is_dir()
              and not i.filename.startswith("lib/ollama/cuda_v")
              and i.header_offset > 1024 * 1024]
    wanted_names = set(i.filename for i in wanted)
    base = min(i.header_offset for i in wanted)
    tail_len = SIZE - base
    print("tail starts at", base, "length MB", round(tail_len / 1048576, 1),
          "wanted files", len(wanted), flush=True)

    with open(TAIL, "wb") as f:
        f.truncate(tail_len)
    step = tail_len // PARTS
    threads = []
    for i in range(PARTS):
        s = base + i * step
        e = SIZE - 1 if i == PARTS - 1 else min(s + step - 1, SIZE - 1)
        t = threading.Thread(target=fetch_range,
                             args=(URL, s, e, i, TAIL, base), daemon=True)
        t.start()
        threads.append(t)
    t0 = time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(5)
        done = sum(progress.values())
        print("tail %.0f/%.0f MB  %.0f KB/s" % (
            done / 1048576, tail_len / 1048576, done / 1024 / max(time.time() - t0, 1)), flush=True)
    for t in threads:
        t.join()
    print("tail ready", os.path.getsize(TAIL), flush=True)

    virtual = PartialZip(TAIL, base, SIZE)
    z2 = zipfile.ZipFile(virtual)
    total = 0
    for info in z2.infolist():
        if info.filename not in wanted_names:
            continue
        print("extract", info.filename, round(info.file_size / 1048576, 2), "MB", flush=True)
        z2.extract(info, OUTDIR)
        total += info.file_size
    print("DONE extracted MB", round(total / 1048576, 1), flush=True)


import urllib.request  # noqa: E402

if __name__ == "__main__":
    main()
