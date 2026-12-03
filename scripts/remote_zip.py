"""Read a remote ZIP via HTTP Range requests, and extract only selected entries.

Usage:
  python remote_zip.py list <url> <size>
  python remote_zip.py extract <url> <size> <outdir> <prefix1> [prefix2 ...]
"""
import io
import os
import sys
import urllib.request
import zipfile

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
opener.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)")]


class RangeReader(io.RawIOBase):
    def __init__(self, url, size):
        self.url = url
        self.size = size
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
            self.pos = self.size + offset
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.pos + n, self.size) - 1
        req = urllib.request.Request(
            self.url, headers={"Range": "bytes=%d-%d" % (self.pos, end)}
        )
        for attempt in range(4):
            try:
                with opener.open(req, timeout=120) as r:
                    data = r.read()
                break
            except Exception as e:
                print("range retry", attempt, repr(e), flush=True)
                if attempt == 3:
                    raise
        self.pos += len(data)
        return data


def main():
    mode, url, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
    z = zipfile.ZipFile(RangeReader(url, size))
    items = z.infolist()
    if mode == "list":
        print("entries", len(items), "total MB", round(sum(i.file_size for i in items) / 1048576, 1))
        for i in items:
            print("%9.2f MB  %s" % (i.file_size / 1048576, i.filename))
    elif mode == "extract":
        outdir = sys.argv[4]
        includes = [p for p in sys.argv[5:] if not p.startswith("!")]
        excludes = [p[1:] for p in sys.argv[5:] if p.startswith("!")]
        total = 0
        for i in items:
            if i.is_dir():
                continue
            if includes and not any(i.filename.startswith(p) for p in includes):
                continue
            if any(i.filename.startswith(p) for p in excludes):
                continue
            print("extracting", i.filename, round(i.file_size / 1048576, 2), "MB", flush=True)
            z.extract(i, outdir)
            total += i.file_size
        print("done, extracted MB", round(total / 1048576, 1), flush=True)


if __name__ == "__main__":
    main()
