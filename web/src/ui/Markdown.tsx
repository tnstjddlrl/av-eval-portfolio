import { marked } from 'marked'

/** 저장소 안의 설명 글(본인이 쓴 원고)을 그린다. 외부 입력은 넣지 않는다. */
export function Markdown({ source }: { source: string }) {
  return <div className="prose" dangerouslySetInnerHTML={{ __html: marked.parse(source, { async: false }) as string }} />
}
