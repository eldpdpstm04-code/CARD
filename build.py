#!/usr/bin/env python3
"""모바일 명함 빌드 — 템플릿 + 폰트 서브셋 + 롯데캐슬 로고 Base64 → 단일 HTML 2종.

  python3 work/card/build.py

결과물
  work/card/index.html            card.bunyanghomeflix.kr
  work/card/sangdong/index.html   card.bunyanghomeflix.kr/sangdong
"""
import base64
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
TPL = ROOT / 'src' / 'card.tpl.html'
LOGO = ROOT / 'assets' / 'lottecastle_castle_gold.png'
FONT_SANS = pathlib.Path('/workspace/work/fonts/PretendardVariable.woff2')
FONT_SERIF = pathlib.Path('/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf')
BUILD = ROOT / 'build'

SERIF_TEXT = '소지훈상동역롯데캐슬시그니처'

# 배포 주소 — https 로 전환할 때 이 한 줄만 바꾸면 og:url · og:image · vCard 주소가 함께 바뀐다.
SITE_ORIGIN = 'http://card.bunyanghomeflix.kr'

VARIANTS = {
    'index.html': {
        'SANGDONG': False,
        'TITLE': '소지훈 팀장 | 분양홈플릭스 모바일 명함',
        'DESC': '명함을 눌러 전화·문자·모델하우스 길찾기를 바로 이용해 보세요 👆',
        'SEO_DESC': '분양홈플릭스 소지훈 팀장 모바일 명함. 7호선 상동역 롯데캐슬 시그니처 분양 상담·방문예약 안내. 모델하우스 부천시 원미구 상동 529-38(부천영상문화단지) · 매일 10:00~17:30. 휴대폰 010-7727-9915 · 현장 1668-2927',
        'SITE_TAG': '분양 중',
        'PAGE_PATH': '/',
        'OG_PATH': '/og-card-v2.jpg',
        'OG_ALT': '분양홈플릭스 소지훈 팀장 모바일 명함 — 010-7727-9915 · 1668-2927',
    },
    'sangdong/index.html': {
        'SANGDONG': True,
        'TITLE': '상동역 롯데캐슬 시그니처 | 소지훈 팀장 (분양홈플릭스)',
        'DESC': '명함을 눌러 전화·문자·모델하우스 길찾기를 바로 이용해 보세요 👆',
        'SEO_DESC': '상동역 롯데캐슬 시그니처 분양 상담. 7호선 상동역 1번 출구 초역세권 · 총 1,859세대 · 계약금 5%(1차 1,000만 원). 모델하우스 부천시 원미구 상동 529-38(부천영상문화단지) · 매일 10:00~17:30. 소지훈 팀장 010-7727-9915 · 현장 1668-2927',
        'SITE_TAG': '메인 현장 · 분양 중',
        'PAGE_PATH': '/sangdong/',
        'OG_PATH': '/sangdong/og-sangdong-v2.jpg',
        'OG_ALT': '상동역 롯데캐슬 시그니처 분양 — 소지훈 팀장 010-7727-9915',
    },
}

IF_RE = re.compile(r'<!--#IF (\w+)-->(.*?)<!--#ENDIF-->', re.S)


def render(tpl: str, flag: bool) -> str:
    def sub(m):
        want = m.group(1) == 'SANGDONG'
        return m.group(2) if want == flag else ''
    return IF_RE.sub(sub, tpl)


def subset(src: pathlib.Path, text: str, out: pathlib.Path, extra=()) -> pathlib.Path:
    BUILD.mkdir(exist_ok=True)
    charset = BUILD / (out.stem + '.txt')
    charset.write_text(text, encoding='utf-8')
    subprocess.run([
        sys.executable, '-m', 'fontTools.subset', str(src),
        f'--text-file={charset}',
        f'--output-file={out}',
        '--flavor=woff2',
        '--layout-features=kern,liga,calt,ccmp,locl,mark,mkmk,tnum',
        '--no-hinting', '--desubroutinize', *extra,
    ], check=True)
    return out


def main():
    tpl = TPL.read_text(encoding='utf-8')
    logo_b64 = base64.b64encode(LOGO.read_bytes()).decode()
    logo_uri = 'data:image/png;base64,' + logo_b64

    rendered = {name: render(tpl, cfg['SANGDONG']) for name, cfg in VARIANTS.items()}

    # 폰트 서브셋 — 두 버전에서 실제 쓰인 글자를 모두 포함
    used = set()
    for html in rendered.values():
        used |= set(re.sub(r'\{\{\w+\}\}', '', html))
    sans_text = ''.join(sorted(used | {chr(c) for c in range(0x20, 0x7F)}))
    serif_text = ''.join(sorted(set(SERIF_TEXT) | {chr(c) for c in range(0x20, 0x7F)}))

    sans = subset(FONT_SANS, sans_text, BUILD / 'card-sans.woff2')
    serif = subset(FONT_SERIF, serif_text, BUILD / 'card-serif.woff2')
    print(f'sans  {len(sans_text):4d}자 {sans.stat().st_size // 1024:4d}KB')
    print(f'serif {len(serif_text):4d}자 {serif.stat().st_size // 1024:4d}KB')
    print(f'logo              {LOGO.stat().st_size // 1024:4d}KB')

    b_sans = base64.b64encode(sans.read_bytes()).decode()
    b_serif = base64.b64encode(serif.read_bytes()).decode()

    for name, cfg in VARIANTS.items():
        html = rendered[name]
        tokens = dict(cfg)
        tokens['CARD_ORIGIN'] = SITE_ORIGIN
        tokens['CARD_PATH'] = cfg['PAGE_PATH'].rstrip('/') or '/'
        tokens['OG_URL'] = SITE_ORIGIN + cfg['PAGE_PATH']
        tokens['OG_IMAGE'] = SITE_ORIGIN + cfg['OG_PATH']
        for key, value in tokens.items():
            if key == 'SANGDONG':
                continue
            html = html.replace('{{%s}}' % key, str(value))
        html = html.replace('{{LOGO}}', logo_uri)
        html = html.replace('{{FONT_SANS}}', b_sans).replace('{{FONT_SERIF}}', b_serif)
        left = re.findall(r'\{\{\w+\}\}', html)
        assert not left, f'치환 안 된 토큰: {left}'
        out = ROOT / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding='utf-8')
        print(f'{name:24s} {out.stat().st_size // 1024:4d}KB')


if __name__ == '__main__':
    main()
