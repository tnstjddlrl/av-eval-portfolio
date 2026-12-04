import { marked } from 'marked'

/** 표는 가로로 밀 수 있는 상자에 담는다 — 열이 많은 표가 휴대폰에서 문서 폭을 늘리지 않게 */
const wrapTables = (html: string) => html.replace(/<table>/g, '<div class="prose-table"><table>').replace(/<\/table>/g, '</table></div>')

/** 저장소 안의 설명 글(본인이 쓴 원고)을 그린다. 외부 입력은 넣지 않는다. */
export function Markdown({ source }: { source: string }) {
  return <div className="prose" dangerouslySetInnerHTML={{ __html: wrapTables(marked.parse(source, { async: false }) as string) }} />
}
