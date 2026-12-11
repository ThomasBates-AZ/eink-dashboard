"""Writes a 2-bit grayscale PNG (4 shades), the format TRMNL firmware expects for gray images.
Pillow can only write 1- or 8-bit grayscale, so this packs the pixels itself."""
import struct
import zlib


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_gray2(img):
    """img: mode "L" image whose pixels are 0, 85, 170 or 255."""
    w, h = img.size
    px = img.tobytes()
    rows = bytearray()
    for y in range(h):
        rows.append(0)  # filter: none
        row = px[y * w:(y + 1) * w]
        for x in range(0, w, 4):
            b = 0
            for i in range(4):
                v = row[x + i] // 85 if x + i < w else 3
                b = (b << 2) | v
            rows.append(b)
    ihdr = struct.pack(">IIBBBBB", w, h, 2, 0, 0, 0, 0)  # bit depth 2, color type 0 (gray)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + _chunk(b"IEND", b"")
