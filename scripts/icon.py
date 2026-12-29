"""Draw brand/icon.png: a route between two points. Not Strava's logo."""

import itertools
import math
import struct
import zlib
from pathlib import Path

SIZE, SCALE = 256, 4
ROUTE = [(62, 196), (104, 118), (150, 158), (194, 62)]
ORANGE, WHITE = (232, 93, 38), (255, 255, 255)


def distance(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def pixel(x, y):
    corner = 56
    cx, cy = min(max(x, corner), SIZE - corner), min(max(y, corner), SIZE - corner)
    if math.hypot(x - cx, y - cy) > corner:
        return (0, 0, 0, 0)
    ends = min(math.dist((x, y), ROUTE[0]), math.dist((x, y), ROUTE[-1]))
    line = min(distance(x, y, a, b) for a, b in itertools.pairwise(ROUTE))
    if ends < 11:
        return (*ORANGE, 255)
    return (*(WHITE if line < 9 or ends < 21 else ORANGE), 255)


rows = bytearray()
for row in range(SIZE):
    rows.append(0)
    for column in range(SIZE):
        samples = [
            pixel(column + (i + 0.5) / SCALE, row + (j + 0.5) / SCALE) for i in range(SCALE) for j in range(SCALE)
        ]
        alpha = sum(s[3] for s in samples)
        color = [round(sum(s[c] * s[3] for s in samples) / alpha) if alpha else 0 for c in range(3)]
        rows += bytes([*color, round(alpha / len(samples))])


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")
(Path(__file__).parent.parent / "custom_components/strava_gateway/brand/icon.png").write_bytes(png)
