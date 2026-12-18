"""Check masked native GPUI captures for gaps along all four rounded borders."""
from math import hypot, atan2, pi
from pathlib import Path
import sys
from PIL import Image


def check_frame(im):
    w, h = im.size
    scale = w / 400
    r = round(16 * scale)
    width = max(1, round(scale))
    # Normalize blue-channel coverage between Twilight background and stroke.
    def ink(x, y):
        _, _, b, a = im.getpixel((x, y))
        return max(0, (b - 49) / (150 - 49)) * a / 255

    strengths = []
    for sx in (1, -1):
        for sy in (1, -1):
            sectors = [0.] * 8
            for i in range(r):
                for j in range(r):
                    dx, dy = r-i-.5, r-j-.5
                    if r-3*width-.5 <= hypot(dx, dy) <= r+.5:
                        section = int(atan2(dy, dx) * 2 / pi * len(sectors))
                        sectors[section] += ink(i if sx == 1 else w-1-i, j if sy == 1 else h-1-j)
            strengths.append([round(v, 2) for v in sectors])
    print(im.size, 'arc ink per sector', strengths)
    assert min(map(min, strengths)) >= 1.6 * scale, 'faded corner sector'
    for i in range(r+1, w-r-1):
        for y in (0, h-1):
            assert max(ink(i, y + (j if y == 0 else -j)) for j in range(3*width)) > .85
    for j in range(r+1, h-r-1):
        for x in (0, w-1):
            assert max(ink(x + (i if x == 0 else -i), j) for i in range(3*width)) > .85


if __name__ == '__main__':
    for filename in sys.argv[1:] or ['out/idle.png']:
        check_frame(Image.open(Path(filename)).convert('RGBA'))
        print('PASS', filename)
