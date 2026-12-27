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
        end, self.gaps = 45016 + 512, []          # free areas [start, end]; 45000..: IP.BIN, volume descriptors, directories
        for a, b in used:
            if a > end: self.gaps.append([end, a])
            end = max(end, b)
        self.moved = []

    @property
    def gap_n(self): return sum(b - a for a, b in self.gaps)

    def read(self, name):
        return self.g.read(name)

    def replace(self, name, data):
        lba, size, rec = self.g.files[name]
        need, have = (len(data) + 2047) // 2048, (size + 2047) // 2048
        if need > have:
            # a grown file moves to the end of the smallest free area that holds it; its old place becomes free
            G = []
            for x, y in sorted(self.gaps + [[lba, lba + have]]):
                if G and G[-1][1] == x: G[-1][1] = y
                else: G.append([x, y])
            fit = [g for g in G if g[1] - g[0] >= need]; assert fit, 'free area full at %s: %d sectors, free %s' % (name, need, sorted(y - x for x, y in G)[-4:])
            g = min(fit, key=lambda g: g[1] - g[0]); g[1] -= need; lba = g[1]; self.gaps = [g for g in G if g[1] > g[0]]
            self.moved.append(name)
        self.g.write_at(lba, data)
        s, o = divmod(rec, 2048)
        d = bytearray(self.g.sectors(s, 1))
        struct.pack_into('<I', d, o + 2, lba); struct.pack_into('>I', d, o + 6, lba)
        struct.pack_into('<I', d, o + 10, len(data)); struct.pack_into('>I', d, o + 14, len(data))
        self.g.write_at(s, d)
        self.g.files[name] = (lba, len(data), rec)
