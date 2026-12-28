"""白背景の GIF を、背景が透明な動く PNG（APNG）にする（標準ライブラリのみ）
GIF は半透明を扱えず、ぼかしのふちに白が残るため、APNG に変える。
使い方: python3 scripts/gif_to_apng.py <入力.gif> <出力.png>"""
import sys

from apng import write_apng
from imgopt import gif_read


def remove_white(color):
    """白の上に重ねると元の色に戻る、いちばん透明な色を返す"""
    if color is None:
        return 0, 0, 0, 0
    alpha = 255 - min(color)
    if alpha == 0:
        return 0, 0, 0, 0
    return (*(max(0, min(255, round((c - 255 + alpha) * 255 / alpha))) for c in color), alpha)


def convert(source, destination):
    width, height, loop, frames = gif_read(source)
    write_apng(destination, width, height, [(delay, [remove_white(p) for p in pixels]) for delay, pixels in frames], loop or 0)


if __name__ == '__main__':
    convert(*sys.argv[1:3])
