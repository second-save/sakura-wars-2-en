"""SEGA SPRED .SPR images of Sakura 1.
s = Spr(bytes); s.n images; s.get(i) -> RGBA picture (None if empty); s.put(i, RGBA picture of the same size); s.save() -> bytes.
Layouts (word 2 of the image chunk): 1/16 = one picture per image (type low nibble 5 = little-endian 1RGB555 with top bit = transparent,
4 = 8-bit, 1 = 4-bit index; 0x10 = LZSS), 2 = map of 32x32 twiddled 4-bit tiles, 3 = rectangles in 256x256 twiddled 4-bit atlases.
Palette: 2048 big-endian BGR555 in layout 1, 1024 ARGB8888 otherwise.  CLI: sw1_spr.py FILE.. = self-check (get, put, save, get)."""
import struct, sys
C5 = [n * 255 // 31 for n in range(32)]


def unlz(s, n):
    ring, p, i, out = bytearray(4096), 0xfee, 0, bytearray()
    while len(out) < n and i < len(s):
        f = s[i]; i += 1
        for b in range(8):
            if len(out) >= n or i >= len(s):
                break
            if f >> b & 1:
                c = s[i]; i += 1; out.append(c); ring[p] = c; p = p + 1 & 4095
            else:
                if i + 1 >= len(s):
                    i = len(s); break
                o, l = s[i] | (s[i + 1] & 0xf0) << 4, (s[i + 1] & 15) + 3; i += 2
                for k in range(l):
                    c = ring[o + k & 4095]; out.append(c); ring[p] = c; p = p + 1 & 4095
    return out[:n]


def lz(d):
    """Greedy LZSS with a 3-byte hash chain."""
    out, i, n, last = bytearray(), 0, len(d), {}
    d = bytes(d)
    while i < n:
        fp = len(out); out.append(0)
        for b in range(8):
            if i >= n:
                break
            best = o = 0
            for j in reversed(last.get(d[i:i + 3], ())[-24:]):
                if i - j > 4078:
                    break
                l = 3
                while l < 18 and i + l < n and d[j + l] == d[i + l]:
                    l += 1
                if l > best:
                    best, o = l, j
                    if l == 18:
                        break
            if best >= 3 and i + 3 <= n:
                r = o + 0xfee & 4095
                out += bytes((r & 255, r >> 4 & 0xf0 | best - 3))
            else:
                best = 1; out[fp] |= 1 << b; out.append(d[i])
            for k in range(i, i + best):
                last.setdefault(d[k:k + 3], []).append(k)
            i += best
    return out


def size(w, h, ty):
    return w * h * {5: 4, 4: 2, 1: 1}.get(ty & 15, 2) // 2


_TW = {}


def twiddle(n):
    """Nibble index of pixel y*n+x in an n x n twiddled texture."""
    if n not in _TW:
        s = [sum((v >> b & 1) << 2 * b for b in range(8)) for v in range(n)]
        _TW[n] = [s[y] | s[x] << 1 for y in range(n) for x in range(n)]
    return _TW[n]


def nib(q, o, k):
    b = q[o + (k >> 1)]
    return b >> 4 if k & 1 else b & 15


def setnib(q, o, k, v):
    j = o + (k >> 1)
    q[j] = q[j] & 15 | v << 4 if k & 1 else q[j] & 0xf0 | v


class Spr:
    def __init__(s, d):
        s.head, s.sec = bytearray(d[:0x100]), []
        for i in range(15):
            o, z, t, x = struct.unpack_from('>4I', d, 16 + 16 * i)
            if not z:
                break
            s.sec.append([t, x, bytearray(d[o:o + z])])
        c = next(c for t, _, c in s.sec if t == 2)
        s.n, _, s.kind = struct.unpack_from('>3H', c)
        s.ihead = c[:16]
        s.ent = [list(struct.unpack_from('>8H', c, 16 + 16 * i)) for i in range(s.n)]
        s.body, s.new = c[16 + 16 * s.n:], {}
        raw = next(c for t, _, c in s.sec if t == 1)[16:]
        if s.kind not in (2, 3):
            s.pal = [(C5[c & 31], C5[c >> 5 & 31], C5[c >> 10 & 31], 255) for c in struct.unpack('>%dH' % (len(raw) // 2), raw)]
        else:
            s.pal = [(raw[k + 1], raw[k + 2], raw[k + 3], raw[k]) for k in range(0, len(raw) - 3, 4)]
        s.grey = not any(raw)

    def data(s, i):
        if i in s.new:
            return s.new[i]
        e = s.ent[i]; o, z = e[4] << 16 | e[5], e[6] << 16 | e[7]
        return s.body[o:o + z]

    def _tiled(s, i):
        """Tile map + tiles of a kind 2 image; type bit 4 = the whole of it is compressed"""
        return unlz(bytes(s.data(i)), 1 << 22) if s.ent[i][2] & 16 else s.data(i)

    def _page(s, k):
        """Offset of atlas page k: u16 page count, 14 bytes, then per page u16 side (64..256), .., u32 offset, u32 size"""
        n = struct.unpack_from('>H', s.body)[0]
        return 16 + 16 * n + struct.unpack_from('>I', s.body, 24 + 16 * k)[0]

    def _px(s, i):
        """[(palette index or None, setter)] is too slow; returns indices/colours as a flat list plus the palette base per pixel."""
        w, h, ty = s.ent[i][:3]
        if s.kind == 3:
            pg, x0, y0 = s.ent[i][4:7]; T = twiddle(256); o = s._page(pg)
            return [nib(s.body, o, T[(y0 + y) * 256 + x0 + x]) for y in range(h) for x in range(w)], s.ent[i][3] * 16
        q = s.data(i) if s.kind != 2 else s._tiled(i)
        if s.kind == 2:
            mo, to, po, mw, mh, n, ts = struct.unpack_from('>3I4H', q); T = twiddle(ts)
            m = struct.unpack_from('<%dH' % (mw * mh), q, mo); out = []
            for y in range(h):
                for x in range(w):
                    v = m[y // ts * mw + x // ts]
                    out.append(-1 if v >= n else nib(q, to + v * ts * ts // 2, T[y % ts * ts + x % ts]))
            return out, 0
        if ty & 16:
            q = unlz(q, size(w, h, ty))
        if ty & 15 == 5:
            return list(struct.unpack('<%dH' % (len(q) // 2), q[:len(q) // 2 * 2])), None
        return ([n for b in q for n in (b >> 4, b & 15)] if ty & 15 == 1 else list(q)), 0

    def get(s, i):
        from PIL import Image
        w, h = s.ent[i][:2]
        if not w or not h:
            return None
        v, base = s._px(i)
        im = Image.new('RGBA', (w, h))
        if base is None:
            t = {c: (C5[c >> 10 & 31], C5[c >> 5 & 31], C5[c & 31], 0 if c >> 15 else 255) for c in set(v)}
        elif s.grey:
            k = 17 if max(v) < 16 else 1
            t = {c: (c * k,) * 3 + (255,) for c in set(v)}
        else:
            t = {c: s.pal[base + c] if c >= 0 else (0, 0, 0, 0) for c in set(v)}
        im.putdata([t[c] for c in v][:w * h])
        return im

    def put(s, i, im):
        """Write a picture back; unchanged pixels keep their original value, the others take the nearest colour the image may use."""
        w, h, ty = s.ent[i][:3]
        assert im.size == (w, h)
        new, old = list(im.convert('RGBA').get_flattened_data()), list(s.get(i).get_flattened_data())
        v, base = s._px(i); v += [0] * (w * h - len(v))
        ch = [k for k in range(w * h) if new[k] != old[k]]
        if s.kind not in (2, 3) and ty & 15 == 5:
            clear = next((c for c in v if c >> 15), 0x83ff)
            for k in ch:
                r, g, b, a = new[k]
                v[k] = clear if a < 128 else (r * 31 + 127) // 255 << 10 | (g * 31 + 127) // 255 << 5 | (b * 31 + 127) // 255
            q = struct.pack('<%dH' % len(v), *v)
        else:
            memo, cnt = {}, {}
            for k, c in zip(v, old):      # a colour already in the picture keeps the index it has there
                cnt.setdefault(c, {}); cnt[c][k] = cnt[c].get(k, 0) + 1
            pref = {c: max(d, key=d.get) for c, d in cnt.items() if max(d, key=d.get) >= 0}

            def near(c, bank, n):
                if c in pref:
                    return pref[c]
                if s.grey:
                    return min(c[0] // (17 if max(v) < 16 else 1), n - 1)
                if (c, bank) not in memo:
                    memo[c, bank] = min(range(n), key=lambda j: sum((x - y) ** 2 * (1 if q else 64 if c[3] < 128 or s.pal[bank + j][3] < 128 else 1)
                                                                 for q, (x, y) in enumerate(zip(c[::-1], s.pal[bank + j][::-1])) if not (c[3] < 128 and q)))
                return memo[c, bank]
            if s.kind == 3:
                pg, x0, y0 = s.ent[i][4:7]; T = twiddle(256); o = s._page(pg)
                for k in ch:
                    setnib(s.body, o, T[(y0 + k // w) * 256 + x0 + k % w], near(new[k], base, 16))
                return
            if s.kind == 2:
                s._put_tiles(i, new, ch, near); return
            n = 16 if ty & 15 == 1 else 256
            for k in ch:
                v[k] = near(new[k], base, n)
            q = bytes(v) if n == 256 else bytes(a << 4 | b for a, b in zip(v[::2], v[1::2]))
        s.new[i] = lz(q) if ty & 16 else bytearray(q)

    def _put_tiles(s, i, new, ch, near):
        """Every map cell gets its own tile, so blank or shared cells can be drawn on. The byte per tile = uses colour 0 (transparent whatever its alpha)."""
        w, h = s.ent[i][:2]; q = s._tiled(i)
        mo, to, po, mw, mh, n, ts, x0, x1 = struct.unpack_from('>3I6H', q); T = twiddle(ts); tz = ts * ts // 2
        m = struct.unpack_from('<%dH' % (mw * mh), q, mo)
        clear = next((j for j in range(16) if s.pal[j][3] == 0), 0)
        tiles, mm, touched = [], [], {(k // w // ts) * mw + k % w // ts for k in ch}
        for c, v in enumerate(m):
            if v >= n and c not in touched:
                mm.append(v); continue
            mm.append(len(tiles)); tiles.append(bytearray(q[to + v * tz:to + v * tz + tz]) if v < n else bytearray([clear * 17]) * tz)
        for k in ch:
            y, x = divmod(k, w)
            setnib(tiles[mm[y // ts * mw + x // ts]], 0, T[y % ts * ts + x % ts], near(new[k], 0, 16))
        uniq = {}                               # cells that look the same share a tile again
        mm = [v if m[c] >= n and c not in touched else uniq.setdefault(bytes(tiles[v]), len(uniq)) for c, v in enumerate(mm)]; tiles = list(uniq)
        flags = bytes(any(b & 15 == 0 or b >> 4 == 0 for b in t) for t in tiles)
        to = mo + (2 * len(mm) + 3 & ~3); po = to + tz * len(tiles)
        s.new[i] = bytearray(struct.pack('>3I6H', mo, to, po, mw, mh, len(tiles), ts, x0, x1)
                             + struct.pack('<%dH' % len(mm), *mm)).ljust(to, b'\0') + b''.join(tiles) + flags
        if s.ent[i][2] & 16:
            s.new[i] = lz(s.new[i])

    def save(s):
        if s.kind == 3 or not s.new:
            tab, body = b''.join(struct.pack('>8H', *e) for e in s.ent), bytes(s.body)
        else:
            tab, body = b'', bytearray()
            for i, e in enumerate(s.ent):
                q = s.data(i)
                while len(body) & 3:
                    body.append(0)
                tab += struct.pack('>4H2I', *e[:4], len(body), len(q)); body += q
        out, pos = bytearray(s.head), 0x100
        for i, (t, x, c) in enumerate(s.sec):
            if t == 2:
                c = s.ihead + tab + body
            while len(out) & 3 and s.new:
                out.append(0); pos += 1
            struct.pack_into('>4I', out, 16 + 16 * i, pos, len(c), t, x); out += c; pos += len(c)
        return bytes(out)


if __name__ == '__main__':
    bad = 0
    for f in sys.argv[1:]:
        d = open(f, 'rb').read(); s = Spr(d)
        same = s.save()[:len(d)] == d[:len(s.save())]
        for i in [i for i in range(s.n) if s.ent[i][0]][:3]:
            a = s.get(i); b = a.copy()
            c = next((p for p in a.get_flattened_data() if p[3] > 127), a.getpixel((0, 0)))
            b.paste(c, (0, 0, 9, 7)); s.put(i, b)
            if Spr(s.save()).get(i).tobytes() != b.tobytes():
                same = False; print('  image', i, 'differs')
        bad += not same; print(f.split('/')[-1], s.kind, s.n, 'ok' if same else 'BAD')
    sys.exit(bad > 0)
