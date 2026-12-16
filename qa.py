#!/usr/bin/env python3
"""모바일 명함 렌더링·기능 검수 (Playwright/Chromium).

  python3 work/card/qa.py

- 390×844 모바일 / 1280×900 데스크톱 렌더링
- 가로 넘침 여부, 콘솔 오류 수집
- tel:/sms: 링크, 유튜브·현장 링크 확인
- '연락처 저장' 클릭 → .vcf 다운로드 캡처 및 내용 검증
- 스크린샷 저장
"""
import pathlib
import re

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'qa'
OUT.mkdir(exist_ok=True)
CHROME = '/workspace/work/pw-browsers/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell'

PAGES = [
    ('main', ROOT / 'index.html'),
    ('sangdong', ROOT / 'sangdong' / 'index.html'),
]
VIEWPORTS = [('mobile', 390, 844), ('small', 360, 800), ('desktop', 1280, 900)]

fails = []


def check(cond, msg):
    print(('  ok   ' if cond else '  FAIL ') + msg)
    if not cond:
        fails.append(msg)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)

    for pname, path in PAGES:
        url = path.as_uri()
        for vname, w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2)
            page = ctx.new_page()
            errors, requests_failed = [], []
            page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('requestfailed', lambda r: requests_failed.append(r.url))

            page.goto(url, wait_until='load')
            page.evaluate('document.fonts.ready')
            page.wait_for_timeout(400)

            print(f'\n[{pname} / {vname} {w}x{h}]')
            check(not errors, f'콘솔 오류 0 (수집: {errors})')
            check(not requests_failed, f'실패한 요청 0 (수집: {requests_failed[:3]})')

            metrics = page.evaluate("""() => ({
                sw: document.documentElement.scrollWidth,
                iw: window.innerWidth,
                bw: document.body.scrollWidth,
                h: document.documentElement.scrollHeight,
                fonts: [...document.fonts].map(f => f.family + ':' + f.status).join(','),
                overflow: [...document.querySelectorAll('*')]
                    .filter(el => el.getBoundingClientRect().right > window.innerWidth + 1
                               || el.getBoundingClientRect().left < -1)
                    .map(el => el.tagName + '.' + el.className).slice(0, 6)
            })""")
            check(metrics['sw'] <= metrics['iw'], f"가로 넘침 없음 (scrollWidth {metrics['sw']} <= innerWidth {metrics['iw']})")
            check(not metrics['overflow'], f"화면 밖으로 나간 요소 없음 ({metrics['overflow']})")
            check('loaded' in metrics['fonts'], f"웹폰트 로드 ({metrics['fonts']})")

            # 연락 링크
            links = page.evaluate("""() => [...document.querySelectorAll('a')].map(a => a.getAttribute('href'))""")
            tel = [l for l in links if l and l.startswith('tel:')]
            sms = [l for l in links if l and l.startswith('sms:')]
            check('tel:01077279915' in tel and 'tel:16682927' in tel, f'전화 링크 2개 {tel}')
            check('sms:01077279915' in sms and 'sms:16682927' in sms, f'문자 링크 2개 {sms}')
            check('https://youtube.com/channel/UCKT2OY9xnWJNJCV1qqiMGww' in links, '유튜브 링크')
            site = page.evaluate("() => document.querySelector('[data-site-link]').href")
            check(site == 'http://sangdong.bunyanghomeflix.kr/', f'현장 링크 = {site}')
            check(page.locator('.site-logo').evaluate('e => e.complete && e.naturalWidth > 0'), '롯데캐슬 로고 표시')

            shot = OUT / f'{pname}_{vname}.png'
            page.screenshot(path=str(shot), full_page=True)
            print('    스크린샷:', shot.relative_to(ROOT.parent.parent))

            # vCard 다운로드
            with page.expect_download() as dl_info:
                page.click('#vcard')
            dl = dl_info.value
            vcf = OUT / f'vcard_{pname}_{vname}.vcf'
            dl.save_as(vcf)
            raw = vcf.read_bytes()
            text = raw.decode('utf-8')
            print('    파일명:', dl.suggested_filename)
            check(dl.suggested_filename.endswith('.vcf'), 'vCard 파일명 .vcf')
            check('BEGIN:VCARD' in text and 'END:VCARD' in text, 'vCard 구조')
            check(raw.count(b'\r\n') >= 10, 'CRLF 줄바꿈')
            check('010-7727-9915' in text and '1668-2927' in text, '두 번호 포함')
            check('youtube.com/channel/UCKT2OY9xnWJNJCV1qqiMGww' in text, '유튜브 URL 포함')
            check('https://card.bunyanghomeflix.kr' in text, '명함 URL 포함')
            check('FN:소지훈 팀장' in text, '이름 표기')
            check(page.locator('#toast').evaluate("e => e.classList.contains('on')"), '저장 안내 토스트 표시')

            page.wait_for_timeout(450)
            page.screenshot(path=str(OUT / f'{pname}_{vname}_toast.png'))
            ctx.close()

    browser.close()

print('\n=== 결과 ===')
print('실패 없음' if not fails else f'실패 {len(fails)}건:\n- ' + '\n- '.join(fails))
