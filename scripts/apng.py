"""動く PNG（APNG）の書き出し（標準ライブラリのみ）"""
import struct

from imgopt import chunk, filt, squeeze


def compress(width, height, pixels):
    rows = [bytearray(v for p in pixels[y * width:(y + 1) * width] for v in p) for y in range(height)]
    return min((squeeze(filt(rows, 4, mode)) for mode in range(6)), key=len)


def write_apng(destination, width, height, frames, loop=0):
    """frames: (表示時間（1/100 秒）, RGBA の画素) の一覧。loop: 繰り返す回数。0 は無限"""
    out = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
    out += chunk(b'acTL', struct.pack('>II', len(frames), loop))
    sequence = 0
    cache = {}
    for i, (delay, pixels) in enumerate(frames):
        pixels = tuple(pixels)
        if pixels not in cache:
            cache[pixels] = compress(width, height, pixels)
        # 前のコマを残さず、画面全体を置き換える
        out += chunk(b'fcTL', struct.pack('>IIIIIHHBB', sequence, width, height, 0, 0, delay, 100, 0, 0))
        sequence += 1
        if i == 0:
            out += chunk(b'IDAT', cache[pixels])
        else:
            out += chunk(b'fdAT', struct.pack('>I', sequence) + cache[pixels])
            sequence += 1
    out += chunk(b'IEND', b'')
    with open(destination, 'wb') as file:
        file.write(out)
    print(f'{destination}: {width}x{height} {len(frames)} コマ {len(out)} バイト')
