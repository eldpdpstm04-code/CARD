#!/usr/bin/env python3
"""롯데캐슬 골드 로고(원본 PNG)의 알파 모양은 그대로 두고, 색면만
샴페인 골드 금속 질감(수직 그라데이션 + 대각선 하이라이트)으로 다시 입힌다.

  python3 work/card/assets/make_champagne_logo.py

입력  assets/lottecastle_castle_gold_source.png   (공식 배포 원본 · 갈색톤 단색 #95785E)
출력  assets/lottecastle_castle_champagne.png     (웹·이미지 명함·공유 카드 공통 사용)
"""
import math
import pathlib

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / 'lottecastle_castle_gold_source.png'
OUT = HERE / 'lottecastle_castle_champagne.png'

# 수직 금속 그라데이션 — 위는 밝은 샴페인 하이라이트, 아래는 깊은 앤티크 골드
STOPS = [
    (0.00, (253, 242, 218)),
    (0.26, (245, 223, 178)),
    (0.52, (228, 197, 141)),
    (0.78, (205, 168, 108)),
    (1.00, (176, 137, 82)),
]
SHEEN_COLOR = (255, 250, 236)
SHEEN_CENTER = 0.34
SHEEN_SIGMA = 0.17
SHEEN_STRENGTH = 0.30


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(t):
    for (t0, c0), (t1, c1) in zip(STOPS, STOPS[1:]):
        if t <= t1:
            return lerp(c0, c1, (t - t0) / (t1 - t0) if t1 > t0 else 0)
    return STOPS[-1][1]


def main():
    im = Image.open(SRC).convert('RGBA')
    w, h = im.size
    src = im.load()
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dst = out.load()

    # 내용이 있는 가로 띠(엠블럼 / 워드마크)를 찾아 각 띠마다 그라데이션을 따로 입힌다
    rows = [any(src[x, y][3] > 20 for x in range(w)) for y in range(h)]
    bands, start = [], None
    for y, filled in enumerate(rows):
        if filled and start is None:
            start = y
        elif not filled and start is not None:
            bands.append((start, y - 1))
            start = None
    if start is not None:
        bands.append((start, h - 1))

    for y0, y1 in bands:
        span = max(1, y1 - y0)
        for y in range(y0, y1 + 1):
            ty = (y - y0) / span
            for x in range(w):
                r, g, b, a = src[x, y]
                if a == 0:
                    continue
                tx = x / (w - 1)
                base = gradient(ty)
                # 대각선 광택 밴드(0.45x + 0.55y)
                d = tx * 0.45 + ty * 0.55
                sheen = SHEEN_STRENGTH * math.exp(-((d - SHEEN_CENTER) ** 2) / (2 * SHEEN_SIGMA ** 2))
                col = lerp(base, SHEEN_COLOR, sheen)
                dst[x, y] = (*col, a)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.save(OUT, optimize=True)
    print(f'{OUT.relative_to(HERE.parent.parent.parent)}  {OUT.stat().st_size // 1024}KB  bands={bands}')


if __name__ == '__main__':
    main()
