# 1단계 배포 기록

- 날짜: 2026-12-01
- 사이트: https://av-eval-portfolio.vercel.app (프로덕션 도메인 — 로그인 없이 열림. 배포마다 생기는 주소는 Vercel 배포 보호로 로그인 필요 → 공유하지 않음)
- 저장소: https://github.com/tnstjddlrl/av-eval-portfolio (공개)
- 결과 기준: v1 1.0.0(커밋 83e094d), 시험용 세트 단 한 번 실행. 사이트 데이터 62MB(정적 출력 80MB, Hobby 업로드 한도 100MB).

## 확인

- 로그인 없는 접근: `/` 200, `/data/index.json` 200(JSON), 장면 직접 주소 200(SPA), MetaDrive 영상 200(video/mp4), 에피소드 gz는 `application/octet-stream`(content-encoding 없음), 없는 `/assets/*` 404.
- 배포본 브라우저 테스트: 8/8 통과(`PLAYWRIGHT_BASE_URL=https://av-eval-portfolio.vercel.app pnpm exec playwright test`).
- 링크 미리보기: `og:image` 절대 주소, 1200×630 이미지 200.

## 성능 (Lighthouse 12)

| 조건 | 점수 | 첫 화면(FCP) | 가장 큰 요소(LCP) | 차단 시간(TBT) | 레이아웃 밀림(CLS) |
|---|---|---|---|---|---|
| 데스크톱 | 96 | 0.4 s | 0.9 s | 0 ms | 0.01 (자리 확보 전 0.17) |
| 모바일(느린 4G + CPU 4배 감속 모의) | 57 | 2.5 s | 3.1 s | 1,970 ms | 0.11 |

- 목표 "첫 화면 2초 이내(일반 회선)"는 데스크톱에서 만족. 모바일 모의 조건에서는 2.5 s.
- 모바일 원인: 메인 JS 실행(라우터·React)과 3D(three.js) 초기화가 메인 스레드를 점유, 한글 글꼴 CSS(gzip 약 104KB).
- 다음 조치 후보(미적용): 3D 초기화를 첫 화면 표시 뒤(유휴 시간)로 미루기, 글꼴 굵기 줄이기(400·700만), 첫 화면 숫자를 3D보다 먼저 그리기.
