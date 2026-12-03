"""Extract CPU-only files from the already-downloaded zip tail (offline)."""
import io
import sys
import zipfile

TAIL, OUTDIR = sys.argv[1], sys.argv[2]
SIZE = 1718318809
BASE = 1674237196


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
        else:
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


z = zipfile.ZipFile(PartialZip(TAIL, BASE, SIZE))
total = 0
for info in z.infolist():
    if info.is_dir() or info.header_offset < BASE or "cuda_v" in info.filename:
        continue
    print("extract", info.filename, round(info.file_size / 1048576, 2), "MB", flush=True)
    z.extract(info, OUTDIR)
    total += info.file_size
print("DONE MB", round(total / 1048576, 1), flush=True)
