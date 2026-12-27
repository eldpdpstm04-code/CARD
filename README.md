# 소지훈 팀장 모바일 명함 (card.bunyanghomeflix.kr)

분양홈플릭스 소지훈 팀장의 모바일 명함. 단일 HTML 파일(외부 요청 0) — 폰트·롯데캐슬 로고가
모두 Base64로 안에 들어 있어 인터넷 없이도 그대로 뜬다.

## 폴더

| 경로 | 배포 주소 | 내용 |
| --- | --- | --- |
| `index.html` | https://card.bunyanghomeflix.kr/ | 통합 명함 (현재 1개 현장) |
| `sangdong/index.html` | https://card.bunyanghomeflix.kr/sangdong/ | 상동역 전용 명함 — 상단 골드 배지 + `메인 현장` 표식 |
| `og-card-v4.jpg` | https://card.bunyanghomeflix.kr/og-card-v4.jpg | 카톡·문자 링크 공유 썸네일 (`og:image`, 1200×630) — 오른쪽 현장 패널에 계약금 2.5% · 초기비용 3,000만 원대 · 계약 시 황금열쇠 증정 · 하단 골드 「👆 명함을 눌러 전화 · 길찾기 바로 연결」 배너 · `og-card.jpg`는 같은 내용의 예전 주소용 사본 (v2·v3 파일은 카톡 캐시된 예전 링크용으로 남겨 둠) |
| `sangdong/og-sangdong-v4.jpg` | https://card.bunyanghomeflix.kr/sangdong/og-sangdong-v4.jpg | 상동역 페이지 공유 썸네일 (1200×630) · `og-sangdong.jpg`는 예전 주소용 사본 |
| `CNAME` | — | `card.bunyanghomeflix.kr` |
| `src/card.tpl.html` | — | 두 페이지의 공통 원본 템플릿 (`<!--#IF SANGDONG-->` 블록이 전용 버전에만 들어감) |
| `build.py` | — | 템플릿 → 단일 HTML 빌드 (Pretendard·Noto Serif 서브셋 + 로고 Base64, og 메타 주소) |
| `image/card_img.tpl.html` · `image/og.tpl.html` · `image/build_images.py` | — | 명함 이미지(내용에 맞춰 1080×1560 → 1620 → 1680 → 1740 … 최대 1920 자동, 현재 1740)·공유 카드(1200×630) 렌더링 스크립트와 원본 |
| `qa.py` | — | Playwright 검수 (390/360/1280 렌더링, 넘침·콘솔·링크·vCard 다운로드) |
| `assets/lottecastle_castle_gold.png` | — | 롯데캐슬 공식 골드 로고 (lottecastle.co.kr 브랜드 스토리 페이지 원본) |
| `qa/` | — | 검수 스크린샷·캡처된 vCard |

## 수정 방법

```bash
python3 work/card/build.py                                   # index.html / sangdong/index.html 다시 생성
LD_LIBRARY_PATH=/workspace/work/root/usr/lib/x86_64-linux-gnu \
  python3 work/card/qa.py                                    # 검수 + 스크린샷 (work/card/qa/)
LD_LIBRARY_PATH=/workspace/work/root/usr/lib/x86_64-linux-gnu \
  python3 work/card/image/build_images.py                    # 명함 이미지 2종 + og 이미지 2종 + 웹 미리보기 3종
```

- **배포 주소(`https` 전환 등)** — `build.py` 맨 위 `SITE_ORIGIN` 한 줄만 고치면 `og:url`·`og:image`·
  canonical·vCard에 저장되는 명함 주소가 두 페이지 모두에서 함께 바뀐다.
- **공유 썸네일** — `image/og.tpl.html` 수정 후 `image/build_images.py` 실행 (v4 파일과 예전 주소 사본을 함께 갱신).
  카톡은 한 번 공유한 링크의 og:image를 캐시하므로, 썸네일을 바꿀 때는 `build.py` 의 `OG_PATH` 를
  `og-card-v5.jpg` 처럼 새 파일명으로 올리고 다시 푸시한다(`?v=` 쿼리보다 파일명 변경이 확실하다).
- **공유 카드 문구** — 제목(`og:title`·`twitter:title`·`<title>`)과 설명(`og:description`·`twitter:description`·`<meta name="description">`)
  모두 `build.py` 의 `TITLE`·`DESC` 한 값으로 통일. 설명을 세 곳에 같이 쓰는 이유는 삼성 문자(RCS) 앱이
  og:description 대신 `<meta name="description">` 을 읽어가기 때문.
- **현장 홈페이지 주소** — `src/card.tpl.html` 안 `const CARD = {...}` 의
  `siteUrl` 한 줄만 고치고 다시 빌드하면 두 페이지에 함께 반영된다.
- **모델하우스 주소·지도 링크** — `CARD` 객체의 `mhAddress`·`mhAccess`·`mhHours`(vCard ADR/NOTE에 저장)와
  `naverUrl`·`kakaoUrl`(지도 버튼 `data-naver-link` / `data-kakao-link`). 주소가 바뀌면
  `href` 속성(정적 값)과 `CARD` 값 두 곳을 함께 고친다. 좌표 기준은 2026-12-27 카카오맵 캡처에서 지훈님이 찍은
  **빨간 점(정확한 모델하우스 위치)** = `37.5073880, 126.7454467` (부천영상문화단지 529-2 안 · 길주로 1).
  (예전 기준이던 카카오맵 `영상문화단지 공영주차장` `37.5084488, 126.7453197` 은 북쪽으로 약 118m 어긋나 교체함 —
  빨간 점을 `오라델떼` `37.5075199, 126.7436942` 와 픽셀 스케일로 교차검증.)
  - 카카오맵 `https://map.kakao.com/link/map/상동역 롯데캐슬 시그니처 모델하우스,37.5073880,126.7454467` — 지도에 핀 + 길찾기 카드가 뜸.
  - 네이버지도 `https://map.naver.com/p/?c=14109238.5870,4510068.0927,17,0,0,0,dh` — 위 좌표를 네이버지도 좌표계(EPSG:3857)로 바꾼 값(`c=x,y,배율,0,0,0,dh`).
    네이버지도에는 `영상문화단지 공영주차장` 장소가 등록돼 있지 않아 검색(`/p/search/…`)으로는 엉뚱한 주차장만 나오고,
    모바일에서는 이 좌표 링크가 `lat`·`lng`를 그대로 실어 네이버지도 앱 지도 화면으로 넘어간다(데스크톱은 지도만 열리고 핀은 없음).
    좌표는 `https://map.naver.com/?lat=37.5073880&lng=126.7454467` 리디렉트(`c=14109238.587009996,4510068.092675569`)로 확인할 수 있다.
- **명함 주소** — `CARD.cardUrl` (vCard에 저장되는 주소).
- **연락처·직함** — `CARD` 객체의 `name/org/dept/title/mobile/office/file`.
- **현장 추가** — `VARIANTS`에 항목을 하나 더하고, 현장 카드 섹션을 변수화하면 `/osong` 같은
  주소를 DNS 손대지 않고 붙일 수 있다.

## 배포 (GitHub Pages)

저장소: https://github.com/eldpdpstm04-code/CARD (main 브랜치에 배포 파일이 올라가 있음)

현재 상태: Pages 사용 중 (`Deploy from a branch` / `main` / `/ (root)`, 커스텀 도메인
`card.bunyanghomeflix.kr`). http로 서빙 중이며 아직 **https 인증서는 발급 전**(Enforce HTTPS 꺼짐).
HTTPS가 켜지면 `build.py`의 `SITE_ORIGIN`을 `https://…`로 바꾸고 다시 빌드해 푸시한다.

1. 저장소 Settings → Pages → Source: `Deploy from a branch` / Branch: `main` / 폴더: `/ (root)`.
2. 도메인 DNS(가비아): `card` 호스트 **CNAME → `eldpdpstm04-code.github.io`** (A 레코드 아님).
3. Pages 화면의 Custom domain에 `card.bunyanghomeflix.kr` 입력 → Enforce HTTPS 체크.
   (기존 `sangdong.bunyanghomeflix.kr` 과 같은 방식)

## 명함 내용 기준

- 이름/직함: 소지훈 팀장 · 소속: 분양홈플릭스 (소유팩토리)
- 휴대폰 010-7727-9915 / 현장 대표 1668-2927 — 표시 + `tel:`·`sms:` 원터치
- 연락처 저장: JavaScript Blob으로 `.vcf` 생성 (두 번호·유튜브·명함 URL·모델하우스 주소/안내 포함)
- 현장: 상동역 롯데캐슬 시그니처 — 7호선 상동역 1번 출구 초역세권 · 총 1,859세대 · **계약금 2.5%(1차 1,000만 원 · 30일 내 잔액)** · **초기비용 3,000만 원대로 입주 시까지** · **계약 시 황금열쇠 증정** (2026-12-18 조건 변경, 웹·이미지·공유카드 공통)
- 모델하우스(견본주택): **경기도 부천시 원미구 길주로 1 (상동 529-2)** · **영상문화단지 (야인 공영주차장 내)** · **7호선 삼산체육관역 5번 출구에서 200m 지점** · 매일 10:00~17:30 · 사전 방문예약제 (2026-12-27 위치·문구 수정)
  — 현장 카드 요약 행 + 네이버지도/카카오맵 버튼 2개, vCard `ADR`(주소)·`NOTE`(주소 + 삼산체육관역 5번 출구 200m + 운영시간)에도 저장
  - **주소는 어르신 고객도 한눈에 읽도록 강조한다** (2026-12-16 적용) — 웹 명함: `18px/800 #FFFFFF`(2026-12-27 `(상동 529-2)`는 줄바꿈으로 분리되지 않게 nowrap), 금색 테두리 박스 안에 `영상문화단지 (야인 공영주차장 내)` `15px/800 #FFF3DC`, `7호선 삼산체육관역 5번 출구에서 200m 지점` `13.5px/700 #E3C894`, `매일 10:00~17:30 · 사전 방문예약제` `14px/700`. 이미지 명함: 주소 `37px/800 #FFFFFF`(`영상문화단지 (야인 공영주차장 내)` `25px/800`, `삼산체육관역 5번 출구 200m` `22px/700` 골드, 운영시간 `22px/700`) — 캔버스 1080×1740 (2026-12-18 분양 조건 2줄 추가로 1620 → 1680, 2026-12-27 주소·안내 2줄 추가로 1680 → 1740). 글자를 더 키우면 `image/build_images.py` 의 `CARD_HEIGHTS` 안에서 자동으로 높이가 잡힌다.
  - **변경 분양 조건 강조** (2026-12-18) — 웹 명함: `.fact--deal`(값 `17px/800 #F8E4B9` + 아래 설명 `11.5px`) 두 줄과 `.fact--gift` 골드 바(`계약 시 황금열쇠 증정`). 이미지 명함: `.deal-v` `31px/800`, `.gift` 골드 바 `30px/800`. 공유 카드: 오른쪽 패널 `.site-deals`(`b` `27px/800`, 설명 `13.5px`)와 `.gift` 알약(`20px/800`).
  - 네이버지도 `map.naver.com/p/?c=14109238.5870,4510068.0927,17,0,0,0,dh` (모델하우스 빨간 점 좌표 37.5073880,126.7454467 로 열림 · 핀 없음)
  - 카카오맵 `map.kakao.com/link/map/상동역 롯데캐슬 시그니처 모델하우스,37.5073880,126.7454467` (핀 + 길찾기 카드)
- 푸터: 소유팩토리 | 대표 소지훈 | 사업자등록번호 761-29-01819
- 공유 메타: `og:type=website`, `og:title`(👆 명함을 눌러 주세요 | …)·`og:description`(전화 · 문자 · 모델하우스 길찾기 바로 연결)·`og:url`·`og:image`(1200×630, `-v4` 파일),
  `twitter:card=summary_large_image` — 카톡은 og를, X·일부 메신저는 twitter를 읽는다.
