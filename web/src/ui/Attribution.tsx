/** nuScenes 출처 표기 — CC BY-NC-SA 4.0은 라이선스 주소를 함께 싣도록 요구한다(최종 검토 Important 2). */
const LICENSE_URL = 'https://creativecommons.org/licenses/by-nc-sa/4.0/'
const TERMS_URL = 'https://www.nuscenes.org/terms-of-use'

/** 전체 문구: 소개 페이지·실제 장면 화면 */
export function NuScenesAttribution() {
  return (
    <>
      실제 도로 장면: <a href={TERMS_URL}>nuScenes</a> (Motional AD Inc.), <a href={LICENSE_URL}>CC BY-NC-SA 4.0</a>. 이 사이트의
      실제 장면 결과는 nuScenes를 가공한 것이며 같은 라이선스를 따릅니다. Motional은 이 사이트를 후원하거나 승인하지 않았습니다.
    </>
  )
}

/** 한 줄 문구: 실제 장면 숫자가 나오는 곳(성적표·실패 분석·첫 화면) */
export function NuScenesSourceLine() {
  return (
    <small className="attribution">
      데이터: <a href={TERMS_URL}>nuScenes</a> (Motional AD Inc.), <a href={LICENSE_URL}>CC BY-NC-SA 4.0</a> · Motional의 후원·승인
      없음 · <a href="/about#data-source">출처 자세히</a>
    </small>
  )
}
