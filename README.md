# 소지훈 팀장 모바일 명함 (card.bunyanghomeflix.kr)

분양홈플릭스 소지훈 팀장의 모바일 명함. 단일 HTML 파일(외부 요청 0) — 폰트·롯데캐슬 로고가
모두 Base64로 안에 들어 있어 인터넷 없이도 그대로 뜬다.

## 폴더

| 경로 | 배포 주소 | 내용 |
| --- | --- | --- |
| `index.html` | https://card.bunyanghomeflix.kr/ | 통합 명함 (현재 1개 현장) |
| `sangdong/index.html` | https://card.bunyanghomeflix.kr/sangdong/ | 상동역 전용 명함 — 상단 골드 배지 + `메인 현장` 표식 |
| `CNAME` | — | `card.bunyanghomeflix.kr` |
| `src/card.tpl.html` | — | 두 페이지의 공통 원본 템플릿 (`<!--#IF SANGDONG-->` 블록이 전용 버전에만 들어감) |
| `build.py` | — | 템플릿 → 단일 HTML 빌드 (Pretendard·Noto Serif 서브셋 + 로고 Base64) |
| `qa.py` | — | Playwright 검수 (390/360/1280 렌더링, 넘침·콘솔·링크·vCard 다운로드) |
| `assets/lottecastle_castle_gold.png` | — | 롯데캐슬 공식 골드 로고 (lottecastle.co.kr 브랜드 스토리 페이지 원본) |
| `qa/` | — | 검수 스크린샷·캡처된 vCard |

## 수정 방법

```bash
python3 work/card/build.py      # index.html / sangdong/index.html 다시 생성
python3 work/card/qa.py         # 검수 + 스크린샷 (work/card/qa/)
```

- **현장 홈페이지 주소(`https` 전환 등)** — `src/card.tpl.html` 안 `const CARD = {...}` 의
  `siteUrl` 한 줄만 고치고 다시 빌드하면 두 페이지에 함께 반영된다.
- **명함 주소** — `CARD.cardUrl` (vCard에 저장되는 주소).
- **연락처·직함** — `CARD` 객체의 `name/org/dept/title/mobile/office/file`.
- **현장 추가** — `VARIANTS`에 항목을 하나 더하고, 현장 카드 섹션을 변수화하면 `/osong` 같은
  주소를 DNS 손대지 않고 붙일 수 있다.

## 배포 (GitHub Pages)

저장소: https://github.com/eldpdpstm04-code/CARD (main 브랜치에 배포 파일이 올라가 있음)

1. 저장소 Settings → Pages 에서 아래 2~4번을 켠다 (아직 Pages 미설정 상태).
2. 저장소 Settings → Pages → Source: `Deploy from a branch` / Branch: `main` / 폴더: `/ (root)`.
3. 도메인 DNS(가비아): `card` 호스트 **CNAME → `eldpdpstm04-code.github.io`** (A 레코드 아님).
4. Pages 화면의 Custom domain에 `card.bunyanghomeflix.kr` 입력 → Enforce HTTPS 체크.
   (기존 `sangdong.bunyanghomeflix.kr` 과 같은 방식)

## 명함 내용 기준

- 이름/직함: 소지훈 팀장 · 소속: 분양홈플릭스 (소유팩토리)
- 휴대폰 010-7727-9915 / 현장 대표 1668-2927 — 표시 + `tel:`·`sms:` 원터치
- 연락처 저장: JavaScript Blob으로 `.vcf` 생성 (두 번호·유튜브·명함 URL 포함)
- 현장: 상동역 롯데캐슬 시그니처 — 7호선 상동역 1번 출구 초역세권 · 총 1,859세대 · 계약금 5%(1차 1,000만 원)
- 푸터: 소유팩토리 | 대표 소지훈 | 사업자등록번호 761-29-01819
