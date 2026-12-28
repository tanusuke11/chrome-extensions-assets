"""白背景の GIF を、背景が透明な動く PNG（APNG）にする（標準ライブラリのみ）
GIF は半透明を扱えず、ぼかしのふちに白が残るため、APNG に変える。
使い方: python3 scripts/gif_to_apng.py <入力.gif> <出力.png>"""
import struct
import sys

from imgopt import chunk, filt, gif_read, squeeze


def remove_white(color):
    """白の上に重ねると元の色に戻る、いちばん透明な色を返す"""
    if color is None:
        return 0, 0, 0, 0
    alpha = 255 - min(color)
    if alpha == 0:
        return 0, 0, 0, 0
    return (*(max(0, min(255, round((c - 255 + alpha) * 255 / alpha))) for c in color), alpha)


def compress(width, height, pixels):
    rows = [bytearray(v for p in pixels[y * width:(y + 1) * width] for v in p) for y in range(height)]
    return min((squeeze(filt(rows, 4, mode)) for mode in range(6)), key=len)


def convert(source, destination):
    width, height, loop, frames = gif_read(source)
    out = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
    out += chunk(b'acTL', struct.pack('>II', len(frames), loop or 0))
    sequence = 0
    cache = {}
    for i, (delay, pixels) in enumerate(frames):
        if pixels not in cache:
            cache[pixels] = compress(width, height, [remove_white(p) for p in pixels])
        # 前のコマを残さず、画面全体を置き換える
        out += chunk(b'fcTL', struct.pack('>IIIIIHHBB', sequence, width, height, 0, 0, delay, 100, 0, 0))
        sequence += 1
        if i == 0:
            out += chunk(b'IDAT', cache[pixels])
        else:
            out += chunk(b'fdAT', struct.pack('>I', sequence) + cache[pixels])
            sequence += 1
    with open(destination, 'wb') as file:
        file.write(out + chunk(b'IEND', b''))
    print(f'{destination}: {width}x{height} {len(frames)} コマ {len(out) + 12} バイト')


if __name__ == '__main__':
    convert(*sys.argv[1:3])
