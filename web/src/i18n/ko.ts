// 사이트의 모든 화면 문구 (한국어 먼저, 영어는 en.ts를 같은 키로 추가)
export const ko = {
  'site.title': '자율주행 평가 도구 포트폴리오',
  'nav.home': '첫 화면',
  'nav.scorecard': '성적표',
  'nav.scenes': '장면',
  'nav.about': '설명',
  'error.notFound': '장면 데이터를 불러오지 못했습니다',
  'error.corrupt': '데이터 파일이 손상되어 열 수 없습니다',
  'error.network': '네트워크 오류로 데이터를 받지 못했습니다',
  'error.webgl': '이 기기에서는 3D 화면을 표시할 수 없습니다',
  'action.retry': '다시 시도',
  'state.loading': '불러오는 중…',
} as const

export type MessageKey = keyof typeof ko
