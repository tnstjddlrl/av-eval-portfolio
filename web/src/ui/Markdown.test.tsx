import { render } from '@testing-library/react'
import { marked } from 'marked'
import { describe, expect, it } from 'vitest'
import { Markdown } from './Markdown'

// 설명 글은 취소선을 쓰지 않는다 — 한 줄에 '0~4초 … 0.5~3초'처럼 물결표가 둘이면 marked(GFM)가 그 사이를 취소선으로 그린다
const articles = import.meta.glob('../content/ko/*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

describe('설명 글 마크다운', () => {
  it('글이 하나 이상 있다', () => {
    expect(Object.keys(articles).length).toBeGreaterThan(5)
  })
  it.each(Object.entries(articles))('%s 에 취소선(<del>)이 생기지 않는다', (_name, source) => {
    expect(marked.parse(source, { async: false }) as string).not.toContain('<del>')
  })
})

describe('Markdown', () => {
  it('표는 가로로 밀 수 있는 상자에 담아 휴대폰 화면 폭을 늘리지 않는다', () => {
    const { container } = render(<Markdown source={'| 가 | 나 |\n|---|---|\n| 1 | 2 |\n\n| 다 |\n|---|\n| 3 |'} />)
    const tables = container.querySelectorAll('table')
    expect(tables).toHaveLength(2)
    tables.forEach((t) => expect(t.parentElement?.classList.contains('prose-table')).toBe(true))
  })
})
