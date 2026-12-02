# nuScenes 이용약관 확인 기록

- 확인일: 2026-12-02
- 확인한 원문: https://www.nuscenes.org/terms-of-use ("Terms of use — Non-Commercial", 2021-11-16 판). 내려받은 데이터에 들어 있는 `LICENSE`(메타데이터·지도 확장 팩 모두 같은 파일)도 같은 약관에 CC BY-NC-SA 4.0 전문이 붙은 것뿐임을 확인했다.
- 받은 데이터: v1.0-trainval 메타데이터, 지도 확장 팩 v1.3, CAN bus 확장 팩 (센서 원본은 받지 않음). 저장 위치 `~/datasets/nuscenes`, 변환물은 `data/nuscenes/`(git 제외).

## 우리에게 걸리는 조항

1. **라이선스**: CC BY-NC-SA 4.0 + 추가 조항("Dataset Terms"). 둘이 충돌하면 추가 조항이 우선.
2. **가공 데이터도 같은 약관**: "Use of any data derived from the Datasets, which may appear in any format such as tables and charts, is also subject to these Dataset Terms." → 사이트의 성적표 숫자, 궤적, 지도, 영상 모두 해당.
3. **비상업**: "not primarily intended for or directed towards commercial advantage or monetary compensation". 예시로 개인 용도·교육 용도. 상업 라이선스 문의는 nuScenes@motional.com.
4. **출처 표기·같은 라이선스(CC BY, SA)**: 사이트에 출처와 CC BY-NC-SA 4.0을 표기하고, 공개하는 가공물도 같은 라이선스로 둔다.
5. **승인 암시·로고 금지**: Motional이 참여·후원·승인한 것처럼 표현하지 않고, Motional 이름·상표·로고를 홍보에 쓰지 않는다(출처 표기를 위한 데이터셋 이름은 예외로 본다).

## 비상업 판단 (사용자 결정, 2026-12-02)

취업용 포트폴리오 사이트에 실제 장면 결과를 싣는 것이 "비상업"(개인 용도)에 해당하는지는 약관에 예시가 없다. 사용자가 다음과 같이 판단했다: 수익이 없는 개인 포트폴리오이므로 비상업 용도이고, 데이터 제공자(Motional)에게 따로 문의하지 않는다.

공개 범위(사용자 결정, 2026-12-02):

- **시험용 장면(nuScenes val 135장면)**: 재생 기록(궤적), 지도, MCAP 내려받기까지 공개한다(`publish --real test`).
- **개발용 장면**: 성적표 숫자와 실패 유형 수만 싣는다.
  - `release-check`는 아래 '공개 범위: 시험용' 줄을 읽는다.
  - 개발용 실제 장면 파일이 공개 묶음에 섞이면 배포를 막는다.
- **출처 표기:** 출처·라이선스 링크와 비승인 문구를 사이트에 싣는다.
  - 내려받는 MCAP 파일에도 메타데이터(`nuscenes-license`)로 넣는다.
- **공개물의 라이선스:** 공개하는 가공물은 같은 라이선스(CC BY-NC-SA 4.0)를 따른다.

## 결정

공개 확인: 예 (2026-12-02, 사용자 판단 — 개인 포트폴리오는 비상업)
공개 범위: 시험용
