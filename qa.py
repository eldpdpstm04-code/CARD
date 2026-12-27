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
from urllib.parse import quote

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

# 네이버지도 — 모델하우스 빨간 점 좌표 37.5073880,126.7454467 에 핀 + 라벨
NAVER_LAT, NAVER_LNG = '37.5073880', '126.7454467'
NAVER_NAME = '상동역 롯데캐슬 시그니처 모델하우스'
NAVER_APP_NAME = 'https://card.bunyanghomeflix.kr'
NAVER_ENC = quote(NAVER_NAME, safe='')
NAVER_WEB = f'https://map.naver.com/p/?title={NAVER_ENC}&lng={NAVER_LNG}&lat={NAVER_LAT}&zoom=16&type=0'
_q = f'lat={NAVER_LAT}&lng={NAVER_LNG}&name={NAVER_ENC}&appname={quote(NAVER_APP_NAME, safe="")}'
NAVER_NMAP = 'nmap://place?' + _q
NAVER_INTENT = ('intent://place?' + _q + '#Intent;scheme=nmap;action=android.intent.action.VIEW;'
                'category=android.intent.category.BROWSABLE;package=com.nhn.android.nmap;'
                'S.browser_fallback_url=' + quote(NAVER_WEB, safe='') + ';end')
UA_ANDROID = ('Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/131.0.0.0 Mobile Safari/537.36')
UA_IOS = ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 '
          '(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1')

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

            # 모델하우스 주소 · 지도 링크
            body_text = page.inner_text('body')
            check('모델하우스' in body_text and '경기도 부천시 원미구 길주로 1 (상동 529-2)' in body_text, '모델하우스 주소 행')
            check('영상문화단지 (야인 공영주차장 내)' in body_text, '모델하우스 위치 문구 — 영상문화단지 (야인 공영주차장 내)')
            check('7호선 삼산체육관역 5번 출구에서 200m 지점' in body_text, '보조 줄 — 7호선 삼산체육관역 5번 출구에서 200m 지점')
            check('529-38' not in body_text and '부천영상문화단지' not in body_text, '예전 주소·문구(상동 529-38 / 부천영상문화단지) 없음')
            check('10:00~17:30' in body_text and '사전 방문예약제' in body_text, '모델하우스 운영시간')

            # 변경 분양 조건 — 계약금 2.5% · 초기비용 3,000만 원대 · 계약 시 황금열쇠 증정
            check('2.5%' in body_text and '(1차 1,000만 원 · 30일 내 잔액)' in body_text, '계약금 2.5% (1차 1,000만 원 · 30일 내 잔액)')
            check('3,000만 원대로' in body_text and '입주 시까지' in body_text, '초기비용 3,000만 원대로 입주 시까지')
            check('계약 시 황금열쇠 증정' in body_text, '계약 시 황금열쇠 증정')
            check('계약금 5%' not in body_text and '5% (' not in body_text, '기존 계약금 5% 문구 없음')
            deals = page.evaluate("""() => {
                const site = document.querySelector('.site').getBoundingClientRect();
                return [...document.querySelectorAll('.fact--deal, .fact--gift')].map(e => {
                    const r = e.getBoundingClientRect();
                    const dd = e.querySelector('dd');
                    return {
                        text: e.innerText.replace(/\\s+/g, ' ').trim(),
                        inside: r.left >= site.left - 0.5 && r.right <= site.right + 0.5 && r.top >= site.top - 0.5 && r.bottom <= site.bottom + 0.5,
                        clipped: dd ? (dd.scrollWidth > dd.clientWidth + 1) : false,
                    };
                });
            }""")
            check(len(deals) == 3 and all(d['inside'] and not d['clipped'] for d in deals),
                  f"분양 조건 3줄이 현장 카드 안에 잘림 없이 표시 ({deals})")
            naver = page.evaluate("() => document.querySelector('[data-naver-link]').href")
            naver_attr = page.evaluate("() => document.querySelector('[data-naver-link]').getAttribute('href')")
            kakao = page.evaluate("() => document.querySelector('[data-kakao-link]').href")
            check(naver == NAVER_WEB and naver_attr == NAVER_WEB, f'네이버지도 링크 = 핀+라벨 웹 지도(좌표 {NAVER_LAT},{NAVER_LNG})')
            check(f'lat={NAVER_LAT}' in naver and f'lng={NAVER_LNG}' in naver and f'title={NAVER_ENC}' in naver,
                  '네이버지도 웹 링크에 위도·경도·라벨(모델하우스) 포함')
            check('14109238' not in naver and '/p/?c=' not in naver, '예전 중심 좌표 링크(c=14109238…) 없음')
            naver_app = page.evaluate("() => window.__CARD.naverApp")
            check(naver_app.get('nmap') == NAVER_NMAP, f"앱 딥링크(iOS) nmap://place?lat=…&lng=…&name=…&appname=… {str(naver_app.get('nmap'))[:64]}…")
            check(naver_app.get('intent') == NAVER_INTENT and 'S.browser_fallback_url=' + quote(NAVER_WEB, safe='') + ';end' in naver_app.get('intent', ''),
                  '앱 딥링크(Android) intent://place?… ;scheme=nmap ;package=com.nhn.android.nmap ;browser_fallback_url=웹 지도 핀 ;end')
            check(NAVER_ENC in naver_app.get('nmap', '') and 'appname=https%3A%2F%2Fcard.bunyanghomeflix.kr' in naver_app.get('intent', ''),
                  '네이버 앱 링크 라벨=상동역 롯데캐슬 시그니처 모델하우스 · appname=card.bunyanghomeflix.kr')
            check(kakao.startswith('https://map.kakao.com/link/map/') and kakao.endswith('37.5073880,126.7454467')
                  and '%EB%AA%A8%EB%8D%B8%ED%95%98%EC%9A%B0%EC%8A%A4' in kakao, f'카카오맵 링크 = {kakao[-60:]}')
            check(all(s not in naver + kakao for s in ('37.5084488', '126.7453197', '14109224.4494', '4510216.9548')),
                  '예전 좌표(공영주차장 37.5084488,126.7453197) 없음')
            check('37.5077705' not in naver + kakao and '126.7443432' not in naver + kakao, '예전 좌표(37.5077705,126.7443432) 없음')
            check(page.evaluate("() => [...document.querySelectorAll('.btn--map')].every(a => a.target === '_blank' && a.rel.includes('noopener'))"), '지도 버튼 새 창 + noopener')
            check(page.locator('.btn--map').count() == 2, f"지도 버튼 2개 (실제 {page.locator('.btn--map').count()})")

            # 현장 카드 내부 순서: 모델하우스 주소 → 지도 버튼 2종 → 현장 홈페이지 → 전화문의
            order = page.evaluate("""() => {
                const all = [...document.querySelectorAll('.site *')];
                const addr = [...document.querySelectorAll('.facts dd')].find(d => d.textContent.includes('길주로 1'));
                const maps = document.querySelector('.site > .map-acts');
                const gold = document.querySelector('.site .btn--gold');
                const phone = document.querySelector('.site .btn--line');
                return {
                    inSiteActs: !!document.querySelector('.site-acts .map-acts'),
                    addr: all.indexOf(addr), maps: all.indexOf(maps), gold: all.indexOf(gold), phone: all.indexOf(phone),
                };
            }""")
            check(order['addr'] >= 0 and order['addr'] < order['maps'] < order['gold'] < order['phone']
                  and not order['inSiteActs'], f"순서: 모델하우스 주소 → 지도 버튼 → 홈페이지 → 전화문의 {order}")

            # 카톡 공유 카드 메타 (og / twitter)
            meta = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('meta[property^=\"og:\"],meta[name^=\"twitter:\"],meta[name=\"description\"]')]
                .map(m => [(m.getAttribute('property') || m.getAttribute('name')), m.getAttribute('content')]))""")
            promo = '전화 · 문자 · 모델하우스 길찾기 바로 연결'
            title = ('👆 명함을 눌러 주세요 | 소지훈 팀장 · 상동역 롯데캐슬' if pname == 'sangdong'
                     else '👆 명함을 눌러 주세요 | 소지훈 팀장 (분양홈플릭스)')
            check(meta.get('og:description') == promo, f"og:description = {meta.get('og:description')}")
            check(meta.get('twitter:description') == promo, 'twitter:description 동일 문구')
            # 삼성 문자(RCS)는 og:description 대신 <meta name="description"> 을 읽는다 → 3종 모두 같은 문구
            check(meta.get('description') == promo, f"meta description = {meta.get('description')}")
            check('초역' not in (meta.get('og:description') or '') and '7호선' not in (meta.get('og:description') or ''), 'og:description 에 기존 현장 문구 없음')
            check('초역' not in (meta.get('description') or '') and '7호선' not in (meta.get('description') or ''), 'meta description 에 기존 현장 문구 없음')
            og_expect = ('http://card.bunyanghomeflix.kr/sangdong/og-sangdong-v4.jpg' if pname == 'sangdong'
                         else 'http://card.bunyanghomeflix.kr/og-card-v4.jpg')
            check(meta.get('og:image') == og_expect, f"og:image 캐시 무효화(v4) = {meta.get('og:image')}")
            check(meta.get('twitter:image') == meta.get('og:image'), 'twitter:image = og:image')
            check(meta.get('og:title') == title, f"og:title = {meta.get('og:title')}")
            check(meta.get('twitter:title') == title, 'twitter:title = og:title')
            check(page.title() == title, f"<title> = {page.title()}")
            check(meta.get('og:image:width') == '1200' and meta.get('og:image:height') == '630', 'og:image 크기 1200×630 표기')
            print('    og:image →', meta.get('og:image'))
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
            check('card.bunyanghomeflix.kr' in text, '명함 URL 포함')
            check('FN:소지훈 팀장' in text, '이름 표기')
            check('ADR;TYPE=WORK' in text and '경기도 부천시 원미구 길주로 1 (상동 529-2, 영상문화단지 야인 공영주차장 내)' in text, 'vCard 모델하우스 주소(ADR)')
            check('NOTE:모델하우스' in text and '7호선 삼산체육관역 5번 출구에서 200m 지점' in text and '10:00~17:30' in text, 'vCard NOTE 주소·삼산체육관역 안내·운영시간')
            check(page.locator('#toast').evaluate("e => e.classList.contains('on')"), '저장 안내 토스트 표시')

            page.wait_for_timeout(450)
            page.screenshot(path=str(OUT / f'{pname}_{vname}_toast.png'))
            ctx.close()

        # ── 네이버지도 버튼: 기기별 클릭 동작 ──────────────────────────────
        src = path.as_uri()
        print(f'\n[{pname} / 네이버지도 기기별 클릭]')

        # Android — 같은 탭에서 intent:// 로 이동(앱에서 핀+라벨), 앱 없으면 browser_fallback_url
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, user_agent=UA_ANDROID, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(src, wait_until='load')
        page.evaluate("() => { window.__navs = []; window.__CARD.openUrl = function (u) { window.__navs.push(u); }; }")
        page.click('[data-naver-link]')
        page.wait_for_timeout(200)
        navs = page.evaluate('() => window.__navs.slice()')
        check(navs == [NAVER_INTENT], f'Android 클릭 → intent://place (핀+라벨, scheme=nmap) 즉시 호출 {str(navs)[:70]}…')
        check(page.url == src and not errors, f'Android 클릭 — 같은 탭에서 이동(새 탭 없음), JS 오류 0 ({errors})')
        page.wait_for_timeout(1600)
        navs = page.evaluate('() => window.__navs.slice()')
        check(navs == [NAVER_INTENT, NAVER_WEB], 'Android 앱이 안 열림(화면 그대로) → 1.5초 뒤 웹 지도 핀으로 폴백')
        page2 = ctx.new_page()
        page2.goto(src, wait_until='load')
        page2.evaluate("""() => {
            window.__navs = [];
            window.__CARD.openUrl = function (u) { window.__navs.push(u); };
            Object.defineProperty(document, 'visibilityState', { configurable: true, get: function () { return window.__hidden ? 'hidden' : 'visible'; } });
        }""")
        page2.click('[data-naver-link]')
        page2.evaluate("() => { window.__hidden = true; document.dispatchEvent(new Event('visibilitychange')); }")
        page2.wait_for_timeout(1800)
        navs2 = page2.evaluate('() => window.__navs.slice()')
        check(navs2 == [NAVER_INTENT], 'Android 앱이 열려 화면이 숨겨지면 → 웹 폴백 안 함')
        page2.close()
        ctx.close()

        # iOS — nmap:// 즉시 호출, 앱이 안 열려 화면이 그대로면 1.5초 뒤 웹 지도 핀으로 폴백
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, user_agent=UA_IOS, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(src, wait_until='load')
        page.evaluate("() => { window.__navs = []; window.__CARD.openUrl = function (u) { window.__navs.push(u); }; }")
        page.click('[data-naver-link]')
        page.wait_for_timeout(200)
        navs = page.evaluate('() => window.__navs.slice()')
        check(navs == [NAVER_NMAP], f'iOS 클릭 → nmap://place 즉시 호출 {str(navs)[:64]}…')
        page.wait_for_timeout(1700)
        navs = page.evaluate('() => window.__navs.slice()')
        check(navs == [NAVER_NMAP, NAVER_WEB], 'iOS 앱 미설치/미실행(화면 그대로) → 1.5초 뒤 웹 지도 핀으로 폴백')
        check(page.url == src and not errors, f'iOS 클릭 — 같은 탭, JS 오류 0 ({errors})')

        page2 = ctx.new_page()
        page2.goto(src, wait_until='load')
        page2.evaluate("""() => {
            window.__navs = [];
            window.__CARD.openUrl = function (u) { window.__navs.push(u); };
            Object.defineProperty(document, 'visibilityState', { configurable: true, get: function () { return window.__hidden ? 'hidden' : 'visible'; } });
        }""")
        page2.click('[data-naver-link]')
        page2.evaluate("() => { window.__hidden = true; document.dispatchEvent(new Event('visibilitychange')); }")
        page2.wait_for_timeout(1800)
        navs2 = page2.evaluate('() => window.__navs.slice()')
        check(navs2 == [NAVER_NMAP], 'iOS 앱이 열려 화면이 숨겨지면 → 웹 폴백 안 함')
        page2.close()
        ctx.close()

        # 데스크톱 — <a target="_blank"> 기본 동작으로 새 탭에 웹 지도 핀
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
        ctx.route('https://map.naver.com/**', lambda route: route.fulfill(status=200, content_type='text/html; charset=utf-8', body='<title>naver stub</title>'))
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(src, wait_until='load')
        with ctx.expect_page() as pop_info:
            page.click('[data-naver-link]')
        popup = pop_info.value
        popup.wait_for_load_state('domcontentloaded')
        check(popup.url == NAVER_WEB, f'데스크톱 클릭 → 새 탭으로 웹 지도 핀 {popup.url[:96]}')
        check(page.url == src and not errors, f'데스크톱 — 원래 탭 그대로, JS 오류 0 ({errors})')
        ctx.close()

    browser.close()

print('\n=== 결과 ===')
print('실패 없음' if not fails else f'실패 {len(fails)}건:\n- ' + '\n- '.join(fails))
