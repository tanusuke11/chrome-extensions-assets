"""透明背景の PNG に動きを付けて、動く PNG（APNG）にする（標準ライブラリのみ）
使い方: python3 scripts/animate.py <動き> <入力.png> <出力.png>
動きは MOTIONS から選ぶ"""
import math
import sys

from apng import write_apng
from imgopt import bbox, png_read

SIZE = 96
SAMPLES = 3


def heart(time):
    """左右に少しだけ揺れながら、強く 1 回、弱く 1 回脈打つ"""
    # 傾いたままふくらむと画像からはみ出すため、まっすぐになる瞬間（.25 と .75）に打つ
    beat = sum(power * math.exp(-((time - at) / .09) ** 2) for at, power in ((.25, 11), (.75, 7)))
    return 84 + beat, 4 * math.cos(2 * math.pi * time)


# (時点, 絵柄の長辺, 角度)
THUMB_KEYS = [(0, 86, 0), (.2, 80, 10), (.4, 93, -14), (.55, 88, -5), (.7, 91, -9), (1, 86, 0)]

# 2 回たたいて少し休む
CLAP_KEYS = [(0, 84, 0), (.1, 79, 3), (.2, 91, 0), (.35, 80, 3), (.45, 91, 0), (.65, 84, 0), (1, 84, 0)]

# 縮んでからはじけ、小さく揺れて戻る
POP_KEYS = [(0, 86, 0), (.2, 78, -6), (.35, 90, 2), (.5, 85, -3), (.65, 88, 2), (.8, 86, 0), (1, 86, 0)]


def interpolate(keys, time):
    for (t0, *start), (t1, *end) in zip(keys, keys[1:]):
        if t0 <= time <= t1:
            ratio = (time - t0) / (t1 - t0)
            ease = ratio * ratio * (3 - 2 * ratio)
            return tuple(a + (b - a) * ease for a, b in zip(start, end))


def thumb(time):
    """少し引いてから、勢いよく前に出す"""
    return interpolate(THUMB_KEYS, time)


def question(time):
    """首をかしげるように、左右に少しだけ傾く"""
    return 88, 5 * math.cos(2 * math.pi * time)


def wave(time):
    """軽く手を振る"""
    return 88, 7 * math.sin(2 * math.pi * time)


def clap(time):
    """手をたたくように、2 回弾む"""
    return interpolate(CLAP_KEYS, time)


def pop(time):
    """クラッカーのようにはじける"""
    return interpolate(POP_KEYS, time)


# 動きの名前: (その時点（0〜1）の絵柄の長辺・角度（度。正は時計回り）を返す関数, コマ数, 1 コマの表示時間（1/100 秒）)
MOTIONS = {
    'heart': (heart, 24, 6),
    'thumb': (thumb, 24, 6),
    'question': (question, 24, 6),
    'wave': (wave, 24, 6),
    'clap': (clap, 20, 5),
    'pop': (pop, 18, 8),
}


def draw(width, height, source, box, content, angle):
    """絵柄を中央に置き、長辺を content にして傾ける。source は透明度を掛けた色"""
    x0, y0, x1, y1 = box
    scale = max(x1 - x0, y1 - y0) / content
    radians = math.radians(angle)
    cos, sin = math.cos(radians) * scale, math.sin(radians) * scale
    center_x, center_y = (x0 + x1) / 2 - .5, (y0 + y1) / 2 - .5
    offsets = [(i + .5) / SAMPLES - SIZE / 2 for i in range(SAMPLES)]
    out = []
    for py in range(SIZE):
        for px in range(SIZE):
            total = [0, 0, 0, 0]
            for oy in offsets:
                for ox in offsets:
                    dx, dy = px + ox, py + oy
                    x, y = center_x + dx * cos + dy * sin, center_y - dx * sin + dy * cos
                    left, top = math.floor(x), math.floor(y)
                    fx, fy = x - left, y - top
                    for sx, sy, w in ((left, top, (1 - fx) * (1 - fy)), (left + 1, top, fx * (1 - fy)), (left, top + 1, (1 - fx) * fy), (left + 1, top + 1, fx * fy)):
                        if w and 0 <= sx < width and 0 <= sy < height:
                            pixel = source[sy * width + sx]
                            if pixel[3]:
                                for c in range(4):
                                    total[c] += pixel[c] * w
            r, g, b, a = (v / SAMPLES ** 2 for v in total)
            alpha = round(a)
            out.append((*(min(255, round(v / a)) for v in (r, g, b)), alpha) if alpha else (0, 0, 0, 0))
    return out


def convert(motion, source, destination):
    width, height, pixels = png_read(source)
    premultiplied = [(r * a, g * a, b * a, a) for r, g, b, a in pixels]
    box = bbox(width, height, pixels)
    pose, count, delay = MOTIONS[motion]
    frames = []
    last_pose = None
    for i in range(count):
        current = pose(i / count)
        if current == last_pose:
            # 止まっている間は、前のコマを長く出して容量を減らす
            frames[-1] = (frames[-1][0] + delay, frames[-1][1])
        else:
            frames.append((delay, draw(width, height, premultiplied, box, *current)))
        last_pose = current
    write_apng(destination, SIZE, SIZE, frames)
    for i, (_, frame) in enumerate(frames):
        edge = [frame[y * SIZE + x][3] for y in range(SIZE) for x in range(SIZE) if x in (0, SIZE - 1) or y in (0, SIZE - 1)]
        if max(edge) > 128:
            print(f'コマ {i}: 絵柄が画像の端にかかっています（{max(edge)}）')


if __name__ == '__main__':
    convert(*sys.argv[1:4])
