# 3A-1 확인 기록: MCAP 내보내기 + Foxglove

- 날짜: 2026-12-02
- 구현: `web/src/mcap/` (브라우저에서 만든다, 결정 기록 0009)

## 1. 공식 라이브러리로 다시 읽기 (자동 테스트)

`web/src/mcap/write.test.ts`
- **TypeScript 공식 리더(`McapIndexedReader`)로 다시 읽어 확인한 것:** MCAP 표식, 토픽 6개, 스키마 4개, 메시지 수, 시각 순서, 한국어 결과 문구
- **크기·속도 기준:** 1000프레임 × 주변 차 30대가 3초·15MB 안
- **스키마 검사(`scene.test.ts`):** 모든 메시지가 Foxglove JSON 스키마(ajv)를 통과함

## 2. 다른 언어의 공식 리더로 교차 확인 (Python `mcap`, 한 번)

로컬 빌드(실제 공개 데이터)의 장면 화면에서 "MCAP 받기"로 받은 두 파일을 `uv run --with mcap`으로 읽었다.

```
test-mid-10048-v2.mcap 2326 msgs (expect 2326) {'/ego_state': 581, '/map': 1, '/plan': 581, '/result': 1, '/scene': 581, '/tf': 581}
  schemas ['avp.EgoState', 'foxglove.FrameTransform', 'foxglove.Log', 'foxglove.SceneUpdate'] t=0.0..58.0s size=2.24MB result: 도착
test-high-10005-v2.mcap 1918 msgs (expect 1918) {'/ego_state': 479, '/map': 1, '/plan': 479, '/result': 1, '/scene': 479, '/tf': 479}
  schemas [...같음] t=0.0..47.8s size=2.37MB result: 차량 충돌 · 교차·회전 차량과 충돌
마지막 /plan(충돌 순간, 계획 없음): 선 0개 = 빈 계획으로 교체됨
```

- 예상 메시지 수 = 프레임 수 × 3(`/tf`, `/scene`, `/ego_state`) + 첫 계획부터의 프레임 수(`/plan`, 끊긴 프레임은 빈 계획) + 2(지도·결과)
- 실제 수가 예상과 일치했다(최종 검토 수정 뒤 다시 받은 파일, 커밋 ab0d1e5).
- 58초 장면을 브라우저에서 만드는 데 약 0.3초가 걸렸다.

## 3. Foxglove에서 열어 보기 — 사용자 확인 대기

Foxglove 앱은 로그인이 필요해 Claude가 직접 열어 볼 수 없다. 확인 방법:

1. 사이트의 아무 장면에서 "MCAP 받기"를 누른다.
2. Foxglove(데스크톱 앱 또는 웹 앱)에서 Open local file로 그 파일을 연다.
3. 3D 패널을 다음과 같이 설정한다.
   - Frame: Display frame `ego`, Follow mode `Heading`(또는 `Position`). 고정 프레임은 루트인 `map`
   - 토픽 `/map`, `/scene`, `/plan` 켜기
4. Plot 패널에 `/ego_state.speed_kmh`를 넣는다.
5. Log 패널에서 `/result`를 본다.

확인 결과: (미확인 — 확인하면 날짜와 화면 설명을 여기에 적는다)
