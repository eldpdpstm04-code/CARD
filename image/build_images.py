#!/usr/bin/env python3
"""모바일 명함 이미지 · 카톡 공유 카드(og:image) 렌더링.

  python3 work/card/image/build_images.py

결과물
  downloads/소지훈_팀장_모바일명함_이미지.jpg            1080×1560 (기본형)
  downloads/소지훈_팀장_모바일명함_상동역_이미지.jpg      1080×1560 (상동역형)
  work/card/og-card.jpg                                 1200×630  (og:image 기본)
  work/card/sangdong/og-sangdong.jpg                    1200×630  (og:image 상동역)
  downloads/모바일명함_공유카드_기본.jpg                 ↑ 확인용 복사본
  downloads/모바일명함_공유카드_상동역.jpg
"""
import base64
import pathlib
import re
import subprocess
import sys

import qrcode
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent          # work/card/image
CARD = ROOT.parent                                      # work/card
WS = CARD.parent.parent                                 # /workspace
DL = WS / 'downloads'
OUT = ROOT / 'out'
CHROME = '/workspace/work/pw-browsers/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell'
FONT_SANS = WS / 'work' / 'fonts' / 'PretendardVariable.woff2'
FONT_SERIF = pathlib.Path('/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf')
LOGO = CARD / 'assets' / 'lottecastle_castle_gold.png'

CARD_URL = 'http://card.bunyanghomeflix.kr/'
SANGDONG_URL = 'http://card.bunyanghomeflix.kr/sangdong/'

VARIANTS = {
    'main': {
        'SANGDONG': False,
        'SITE_TAG': '분양 중',
        'QR_URL': 'card.bunyanghomeflix.kr',
        'QR_TARGET': CARD_URL,
        'CARD_JPG': DL / '소지훈_팀장_모바일명함_이미지.jpg',
        'OG_JPG': CARD / 'og-card.jpg',
        'OG_COPY': DL / '모바일명함_공유카드_기본.jpg',
    },
    'sangdong': {
        'SANGDONG': True,
        'SITE_TAG': '메인 현장',
        'QR_URL': 'card.bunyanghomeflix.kr/sangdong',
        'QR_TARGET': SANGDONG_URL,
        'CARD_JPG': DL / '소지훈_팀장_모바일명함_상동역_이미지.jpg',
        'OG_JPG': CARD / 'sangdong' / 'og-sangdong.jpg',
        'OG_COPY': DL / '모바일명함_공유카드_상동역.jpg',
    },
}

IF_RE = re.compile(r'<!--#IF (\w+)-->(.*?)<!--#ENDIF-->', re.S)
TOKEN_RE = re.compile(r'\{\{\w+\}\}')


def render_tpl(tpl: str, sangdong: bool) -> str:
    def sub(m):
        return m.group(2) if (m.group(1) == 'SANGDONG') == sangdong else ''
    return IF_RE.sub(sub, tpl)


def subset(src: pathlib.Path, text: str, name: str) -> pathlib.Path:
    OUT.mkdir(parents=True, exist_ok=True)
    charset = OUT / f'{name}.txt'
    charset.write_text(text, encoding='utf-8')
    out = OUT / f'{name}.woff2'
    subprocess.run([
        sys.executable, '-m', 'fontTools.subset', str(src),
        f'--text-file={charset}', f'--output-file={out}', '--flavor=woff2',
        '--layout-features=kern,liga,calt,ccmp,locl,mark,mkmk,tnum',
        '--no-hinting', '--desubroutinize',
    ], check=True)
    return out


def make_qr(url: str, name: str) -> pathlib.Path:
    OUT.mkdir(parents=True, exist_ok=True)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#0B1622', back_color='#F6F0E1').convert('RGB')
    path = OUT / f'{name}.png'
    img.save(path)
    return path


def b64(path: pathlib.Path, mime: str) -> str:
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


def shoot(page, html: pathlib.Path, w: int, h: int, out_png: pathlib.Path):
    page.set_viewport_size({'width': w, 'height': h})
    page.goto(html.as_uri(), wait_until='load')
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(350)
    page.screenshot(path=str(out_png), clip={'x': 0, 'y': 0, 'width': w, 'height': h})


def to_jpg(png: pathlib.Path, dst: pathlib.Path, w: int, h: int):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(png) as im:
        im = im.convert('RGB').resize((w, h), Image.LANCZOS)
        im.save(dst, 'JPEG', quality=92, subsampling=0, optimize=True, progressive=True)
    print(f'  {dst.relative_to(WS)}  {dst.stat().st_size // 1024}KB')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    card_tpl = (ROOT / 'card_img.tpl.html').read_text(encoding='utf-8')
    og_tpl = (ROOT / 'og.tpl.html').read_text(encoding='utf-8')
    logo_uri = b64(LOGO, 'image/png')

    # 폰트 서브셋 — 두 템플릿에서 실제 쓰인 글자 전부
    used = set()
    for tpl in (card_tpl, og_tpl):
        for sv in (False, True):
            used |= set(TOKEN_RE.sub('', render_tpl(tpl, sv)))
        used |= set(re.sub(r'\{[^}]*\}', '', tpl))
    ascii_set = {chr(c) for c in range(0x20, 0x7F)}
    sans = subset(FONT_SANS, ''.join(sorted(used | ascii_set)), 'img-sans')
    serif = subset(FONT_SERIF, ''.join(sorted(used | ascii_set)), 'img-serif')
    font_sans = b64(sans, 'font/woff2')
    font_serif = b64(serif, 'font/woff2')
    print(f'fonts: sans {sans.stat().st_size // 1024}KB, serif {serif.stat().st_size // 1024}KB')

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        ctx = browser.new_context(device_scale_factor=3, viewport={'width': 1080, 'height': 1560})
        page = ctx.new_page()

        for key, cfg in VARIANTS.items():
            subs = {
                'FONT_SANS': font_sans, 'FONT_SERIF': font_serif, 'LOGO': logo_uri,
                'SITE_TAG': cfg['SITE_TAG'], 'QR_URL': cfg['QR_URL'],
                'QR': b64(make_qr(cfg['QR_TARGET'], f'qr-{key}'), 'image/png'),
            }
            for kind, tpl, size in (('card', card_tpl, (1080, 1560)), ('og', og_tpl, (1200, 630))):
                html = render_tpl(tpl, cfg['SANGDONG'])
                for k, v in subs.items():
                    html = html.replace('{{%s}}' % k, v)
                left = TOKEN_RE.findall(html)
                assert not left, f'치환 안 된 토큰({key}/{kind}): {left}'
                src = OUT / f'{key}-{kind}.html'
                src.write_text(html, encoding='utf-8')
                png = OUT / f'{key}-{kind}.png'
                shoot(page, src, *size, png)
                if kind == 'card':
                    to_jpg(png, cfg['CARD_JPG'], 1080, 1560)
                else:
                    to_jpg(png, cfg['OG_JPG'], 1200, 630)
                    to_jpg(png, cfg['OG_COPY'], 1200, 630)

        browser.close()
    print('done')


if __name__ == '__main__':
    main()
