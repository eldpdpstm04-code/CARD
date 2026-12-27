#!/usr/bin/env python3
"""모바일 명함 이미지 · 카톡 공유 카드(og:image) 렌더링.

  LD_LIBRARY_PATH=/workspace/work/root/usr/lib/x86_64-linux-gnu python3 work/card/image/build_images.py

결과물
  downloads/소지훈_팀장_모바일명함_이미지.jpg            1080×1560(또는 1620) (기본형)
  downloads/소지훈_팀장_모바일명함_상동역_이미지.jpg      1080×1560(또는 1620) (상동역형)
  work/card/og-card-v4.jpg                              1200×630  (og:image 기본)
  work/card/og-card.jpg                                 1200×630  (같은 내용 — 예전 주소용)
  work/card/sangdong/og-sangdong-v4.jpg                 1200×630  (og:image 상동역)
  work/card/sangdong/og-sangdong.jpg                    1200×630  (같은 내용 — 예전 주소용)
  downloads/모바일명함_공유카드_기본.jpg                 ↑ 확인용 복사본
  downloads/모바일명함_공유카드_상동역.jpg
  downloads/모바일명함_미리보기.png                      390px 웹 명함 캡처 (기본형)
  downloads/모바일명함_상동역_미리보기.png               390px 웹 명함 캡처 (상동역형)
  downloads/모바일명함_데스크톱_미리보기.png             1280px 웹 명함 캡처

카드 이미지 높이는 내용에 맞춰 정해진다(1560 우선, 넘치면 1620 → 1680 → 1740 → 1800 → 1860 → 1920). 두 장은 같은 높이를 쓴다.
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
LOGO = CARD / 'assets' / 'lottecastle_castle_champagne.png'  # assets/make_champagne_logo.py 로 생성

CARD_URL = 'http://card.bunyanghomeflix.kr/'
SANGDONG_URL = 'http://card.bunyanghomeflix.kr/sangdong/'

# 카드 이미지 후보 높이 — 1560 에서 시작해 내용이 넘치면 1620 으로 늘린다
CARD_HEIGHTS = (1560, 1620, 1680, 1740, 1800, 1860, 1920)
CARD_W = 1080

VARIANTS = {
    'main': {
        'SANGDONG': False,
        'SITE_TAG': '분양 중',
        'QR_URL': 'card.bunyanghomeflix.kr',
        'QR_TARGET': CARD_URL,
        'PREVIEW': DL / '모바일명함_미리보기.png',
        'CARD_JPG': DL / '소지훈_팀장_모바일명함_이미지.jpg',
        'OG_JPG': CARD / 'og-card-v4.jpg',
        'OG_LEGACY': CARD / 'og-card.jpg',
        'OG_COPY': DL / '모바일명함_공유카드_기본.jpg',
    },
    'sangdong': {
        'SANGDONG': True,
        'SITE_TAG': '메인 현장',
        'QR_URL': 'card.bunyanghomeflix.kr/sangdong',
        'QR_TARGET': SANGDONG_URL,
        'PREVIEW': DL / '모바일명함_상동역_미리보기.png',
        'CARD_JPG': DL / '소지훈_팀장_모바일명함_상동역_이미지.jpg',
        'OG_JPG': CARD / 'sangdong' / 'og-sangdong-v4.jpg',
        'OG_LEGACY': CARD / 'sangdong' / 'og-sangdong.jpg',
        'OG_COPY': DL / '모바일명함_공유카드_상동역.jpg',
    },
}

IF_RE = re.compile(r'<!--#IF (\w+)-->(.*?)<!--#ENDIF-->', re.S)
TOKEN_RE = re.compile(r'\{\{\w+\}\}')

# 내용이 캔버스를 넘는지 재고, 넘친 요소를 이름으로 돌려준다
MEASURE_JS = """(args) => {
  const [W, H] = args;
  const card = document.querySelector('.card');
  const els = [card, ...card.querySelectorAll('*')].filter(e => !e.classList.contains('frame'));
  const bad = [];
  let maxBottom = 0, maxRight = 0;
  for (const e of els) {
    const r = e.getBoundingClientRect();
    if (!r.width && !r.height) continue;
    if (e !== card) {
      maxBottom = Math.max(maxBottom, r.bottom);
      maxRight = Math.max(maxRight, r.right);
    }
    const name = e.tagName.toLowerCase() + (e.className ? '.' + String(e.className).trim().split(/\\s+/).join('.') : '');
    if (r.bottom > H + 0.5 || r.right > W + 0.5 || r.left < -0.5 || r.top < -0.5) {
      bad.push(name + ' [' + Math.round(r.left) + ',' + Math.round(r.top) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ']');
    }
  }
  const foot = card.querySelector('.foot');
  const footBottom = foot ? foot.getBoundingClientRect().bottom : null;
  return {maxBottom: maxBottom, maxRight: maxRight, footBottom: footBottom, bad: bad.slice(0, 8), count: bad.length};
}"""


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


def load(page, html: pathlib.Path, w: int, h: int):
    page.set_viewport_size({'width': w, 'height': h})
    page.goto(html.as_uri(), wait_until='load')
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(350)


def shoot(page, html: pathlib.Path, w: int, h: int, out_png: pathlib.Path):
    load(page, html, w, h)
    page.screenshot(path=str(out_png), clip={'x': 0, 'y': 0, 'width': w, 'height': h})


def to_jpg(png: pathlib.Path, dst: pathlib.Path, w: int, h: int):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(png) as im:
        im = im.convert('RGB').resize((w, h), Image.LANCZOS)
        im.save(dst, 'JPEG', quality=92, subsampling=0, optimize=True, progressive=True)
    print(f'  {dst.relative_to(WS)}  {dst.stat().st_size // 1024}KB')


def check_and_shoot(page, html: pathlib.Path, w: int, h: int, out_png: pathlib.Path, label: str):
    """경계 검사 → 통과하면 캡처. 넘친 요소가 있으면 예외."""
    load(page, html, w, h)
    m = page.evaluate(MEASURE_JS, [w, h])
    slack = round(h - m['footBottom'], 1) if m.get('footBottom') else None
    print(f'  {label}: 하단 여유 {slack}px, 경계 이탈 {m["count"]}개')
    if m['bad']:
        print('    이탈 요소:', ' | '.join(m['bad']))
    if m['count']:
        raise SystemExit(f'{label}: 캔버스 경계를 넘는 요소 {m["count"]}개')
    page.screenshot(path=str(out_png), clip={'x': 0, 'y': 0, 'width': w, 'height': h})
    return m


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
        ctx = browser.new_context(device_scale_factor=3, viewport={'width': CARD_W, 'height': CARD_HEIGHTS[0]})
        page = ctx.new_page()

        # 1) QR · 폰트 치환값 만들기
        subs = {}
        for key, cfg in VARIANTS.items():
            subs[key] = {
                'FONT_SANS': font_sans, 'FONT_SERIF': font_serif, 'LOGO': logo_uri,
                'SITE_TAG': cfg['SITE_TAG'], 'QR_URL': cfg['QR_URL'],
                'QR': b64(make_qr(cfg['QR_TARGET'], f'qr-{key}'), 'image/png'),
            }

        def render_card(key: str, H: int) -> pathlib.Path:
            html = render_tpl(card_tpl, VARIANTS[key]['SANGDONG'])
            for k, v in subs[key].items():
                html = html.replace('{{%s}}' % k, v)
            html = html.replace('{{H}}', str(H))
            left = TOKEN_RE.findall(html)
            assert not left, f'치환 안 된 토큰({key}/card): {left}'
            src = OUT / f'{key}-card-{H}.html'
            src.write_text(html, encoding='utf-8')
            return src

        # 2) 두 장이 들어가는 가장 작은 높이 고르기
        H = None
        for cand in CARD_HEIGHTS:
            fits = True
            for key in VARIANTS:
                src = render_card(key, cand)
                load(page, src, CARD_W, cand)
                m = page.evaluate(MEASURE_JS, [CARD_W, cand])
                print(f'높이 {cand}: {key:8s} footerBottom {round(m["footBottom"], 1) if m.get("footBottom") else None} / 이탈 {m["count"]}개')
                if m['count']:
                    print('    이탈 요소:', ' | '.join(m['bad']))
                    fits = False
                    break
            if fits:
                H = cand
                break
        if H is None:
            raise SystemExit('카드 내용이 어떤 후보 높이에도 들어가지 않습니다')
        print(f'카드 캔버스: {CARD_W}×{H}')

        ctx.close()
        ctx = browser.new_context(device_scale_factor=3, viewport={'width': CARD_W, 'height': H})
        page = ctx.new_page()

        # 3) 카드 이미지 2종 — 경계 검사 후 캡처
        for key, cfg in VARIANTS.items():
            src = render_card(key, H)
            png = OUT / f'{key}-card.png'
            check_and_shoot(page, src, CARD_W, H, png, f'{key} card')
            to_jpg(png, cfg['CARD_JPG'], CARD_W, H)

        # 4) og:image 2종 (1200×630)
        for key, cfg in VARIANTS.items():
            html = render_tpl(og_tpl, cfg['SANGDONG'])
            for k, v in subs[key].items():
                html = html.replace('{{%s}}' % k, v)
            html = html.replace('{{H}}', '630')
            left = TOKEN_RE.findall(html)
            assert not left, f'치환 안 된 토큰({key}/og): {left}'
            src = OUT / f'{key}-og.html'
            src.write_text(html, encoding='utf-8')
            png = OUT / f'{key}-og.png'
            check_and_shoot(page, src, 1200, 630, png, f'{key} og')
            to_jpg(png, cfg['OG_JPG'], 1200, 630)
            to_jpg(png, cfg['OG_LEGACY'], 1200, 630)   # 예전 주소로 캐시된 링크도 새 디자인을 보게
            to_jpg(png, cfg['OG_COPY'], 1200, 630)

        browser.close()

    # 5) 웹 명함 미리보기 (로컬 빌드본 기준)
    card_pages = {
        'main': CARD / 'index.html',
        'sangdong': CARD / 'sangdong' / 'index.html',
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        for key, cfg in VARIANTS.items():
            ctx = browser.new_context(viewport={'width': 390, 'height': 900}, device_scale_factor=2)
            page = ctx.new_page()
            load(page, card_pages[key], 390, 900)
            page.screenshot(path=str(cfg['PREVIEW']), full_page=True)
            print(f'  {cfg["PREVIEW"].relative_to(WS)}  {Image.open(cfg["PREVIEW"]).size}')
            ctx.close()
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900}, device_scale_factor=2)
        page = ctx.new_page()
        load(page, card_pages['sangdong'], 1280, 900)
        desk = DL / '모바일명함_데스크톱_미리보기.png'
        page.screenshot(path=str(desk), full_page=True)
        print(f'  {desk.relative_to(WS)}  {Image.open(desk).size}')
        ctx.close()
        browser.close()

    print('done')


if __name__ == '__main__':
    main()
