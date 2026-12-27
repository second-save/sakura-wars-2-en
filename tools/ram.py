"""Main memory of the Dreamcast out of a Flycast save state: ram.py STATE OUT (16 MB, address 0x8c000000 at 0)"""
import struct, sys, zlib


def ram(path):
    b = open(path, 'rb').read(); p = b.index(b'#RZIPv\x01#') + 8; size, = struct.unpack_from('<Q', b, p + 4); p += 12; o = b''
    while len(o) < size: n, = struct.unpack_from('<I', b, p); o += zlib.decompress(b[p + 4:p + 4 + n]); p += 4 + n
    i = o.index(open('work/s2d1/1_SK2.BIN', 'rb').read()[0x400:0x480]) - 0x10400; return o[i:i + (16 << 20)]


if __name__ == '__main__': open(sys.argv[2], 'wb').write(ram(sys.argv[1]))
