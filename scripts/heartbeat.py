"""透明背景の PNG を、心臓のように脈打つ動く PNG（APNG）にする（標準ライブラリのみ）
使い方: python3 scripts/heartbeat.py <入力.png> <出力.png>"""
import math
import sys

from apng import write_apng
from imgopt import bbox, png_read

SIZE = 96
# (表示時間（1/100 秒）, 絵柄の長辺)。強く 1 回、弱く 1 回打って休む
BEATS = [(30, 78), (4, 83), (4, 89), (6, 94), (4, 90), (4, 84), (6, 79), (4, 83), (6, 87), (4, 84), (4, 80)]


def resize(width, height, pixels, content):
    """絵柄を中央に置き、長辺が content になる大きさにする"""
    x0, y0, x1, y1 = bbox(width, height, pixels)
    scale = content / max(x1 - x0, y1 - y0)
    radius = max(1, 1 / scale)

    def weights(center, length):
        result = []
        for i in range(SIZE):
            position = (i + .5 - SIZE / 2) / scale + center
            near = range(math.floor(position - radius - .5), math.ceil(position + radius + .5) + 1)
            row = [(j, max(0, 1 - abs(j + .5 - position) / radius)) for j in near]
            total = sum(w for _, w in row)
            result.append([(j, w / total) for j, w in row if w and 0 <= j < length])
        return result

    # ふちの色がにじまないよう、透明度を掛けた色で計算する
    source = [(r * a, g * a, b * a, a) for r, g, b, a in pixels]
    columns, rows = weights((x0 + x1) / 2, width), weights((y0 + y1) / 2, height)
    lines = [[[sum(source[y * width + j][c] * w for j, w in col) for c in range(4)] for col in columns] for y in range(height)]
    out = []
    for row in rows:
        for x in range(SIZE):
            r, g, b, a = (sum(lines[j][x][c] * w for j, w in row) for c in range(4))
            alpha = round(a)
            out.append((*(min(255, round(v / a)) for v in (r, g, b)), alpha) if alpha else (0, 0, 0, 0))
    return out


def convert(source, destination):
    image = png_read(source)
    write_apng(destination, SIZE, SIZE, [(delay, resize(*image, content)) for delay, content in BEATS])


if __name__ == '__main__':
    convert(*sys.argv[1:3])
