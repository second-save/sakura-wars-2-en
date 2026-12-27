"""Build a patched GDI: clone the original tracks (APFS copy-on-write), replace files in place or in the free area."""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex
from gdi import Gdi


class Disc:
    def __init__(self, key, out):
        src = ex.disc(key)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        for f in glob.glob(glob.escape(os.path.dirname(src)) + '/*'):
            name = 'disc.gdi' if f.endswith('.gdi') else os.path.basename(f)
            subprocess.check_call(['cp', '-c', f, os.path.join(out, name)])   # clone: no extra disk space
        for f in glob.glob(out + '/*'):
            os.chmod(f, 0o644)
        self.g = Gdi(os.path.join(out, 'disc.gdi'))
        used = sorted((l, l + (s + 2047) // 2048) for l, s, _ in self.g.files.values())
        end, gaps = 45016 + 512, []          # 45000..: IP.BIN, volume descriptors, directories
        for a, b in used:
            if a > end:
                gaps.append((a - end, end))
            end = max(end, b)
        self.gap_n, self.gap = max(gaps)
        self.moved = []

    def read(self, name):
        return self.g.read(name)

    def replace(self, name, data):
        lba, size, rec = self.g.files[name]
        need, have = (len(data) + 2047) // 2048, (size + 2047) // 2048
        if need > have:
            # keep the original data's distance from the hub as is; only grown files move to the free area
            assert need <= self.gap_n, 'free area full at ' + name
            self.gap_n -= need
            lba = self.gap + self.gap_n
            self.moved.append(name)
        self.g.write_at(lba, data)
        s, o = divmod(rec, 2048)
        d = bytearray(self.g.sectors(s, 1))
        struct.pack_into('<I', d, o + 2, lba); struct.pack_into('>I', d, o + 6, lba)
        struct.pack_into('<I', d, o + 10, len(data)); struct.pack_into('>I', d, o + 14, len(data))
        self.g.write_at(s, d)
        self.g.files[name] = (lba, len(data), rec)
