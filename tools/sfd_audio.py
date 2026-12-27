"""ADX sound of a film whose sound ffmpeg takes for mp2: sfd_audio.py IN.SFD OUT.adx"""
import sys


def adx(d):
    i, out = 0, []
    while i < len(d) - 6:
        i = d.find(b'\0\0\1', i)
        if i < 0: break
        t = d[i + 3]
        if t == 0xba: i += 12; continue
        if t < 0xbb: i += 4; continue
        n = int.from_bytes(d[i + 4:i + 6], 'big'); p = d[i + 6:i + 6 + n]; i += 6 + n
        if 0xc0 <= t < 0xe0:
            k = 0
            while p[k] == 0xff: k += 1
            if p[k] >> 6 == 1: k += 2
            k += {2: 5, 3: 10}.get(p[k] >> 4, 1); out.append(p[k:])
    out = b''.join(out); assert out[:2] == b'\x80\0' and b'(c)CRI' in out[:4096], out[:8].hex()
    return out


if __name__ == '__main__': open(sys.argv[2], 'wb').write(adx(open(sys.argv[1], 'rb').read()))
