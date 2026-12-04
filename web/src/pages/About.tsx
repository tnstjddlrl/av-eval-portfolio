import { useEffect, type ReactNode } from 'react'
import aiDisclosure from '../content/ko/ai-disclosure.md?raw'
import cameraE2E from '../content/ko/camera-e2e.md?raw'
import evaluation from '../content/ko/evaluation-method.md?raw'
import failureAgent from '../content/ko/failure-agent.md?raw'
import limitations from '../content/ko/limitations.md?raw'
import liveMonitoring from '../content/ko/live-monitoring.md?raw'
import mcapFoxglove from '../content/ko/mcap-foxglove.md?raw'
import runLedger from '../content/ko/run-ledger.md?raw'
import realScenes from '../content/ko/real-scenes.md?raw'
import v1 from '../content/ko/v1-lane-keeping.md?raw'
import v2 from '../content/ko/v2-frenet.md?raw'
import webTool from '../content/ko/web-tool.md?raw'
import { t } from '../i18n'
import { NuScenesAttribution } from '../ui/Attribution'
import { Markdown } from '../ui/Markdown'

/** 설명 글 순서: 운전자 → 평가 → 도구 → 한계·공개. id는 다른 화면이 링크하는 주소(#failure-agent, #data-source)라 바꾸지 않는다. */
const SECTIONS: { id: string; title: string; body: ReactNode }[] = [
  { id: 'v1', title: 'v1 차선 유지', body: <Markdown source={v1} /> },
  { id: 'v2', title: 'v2 차선 변경·회피', body: <Markdown source={v2} /> },
  { id: 'evaluation', title: '평가 방법', body: <Markdown source={evaluation} /> },
  { id: 'real-scenes', title: '실제 도로 장면 평가', body: <Markdown source={realScenes} /> },
  { id: 'web-tool', title: '웹 평가 도구는 어떻게 만들었나', body: <Markdown source={webTool} /> },
  { id: 'mcap', title: 'MCAP·Foxglove로 보기', body: <Markdown source={mcapFoxglove} /> },
  { id: 'live-monitoring', title: '다중 실행 관제와 명령 채널', body: <Markdown source={liveMonitoring} /> },
  { id: 'ledger', title: '실행·데이터 원장', body: <Markdown source={runLedger} /> },
  { id: 'failure-agent', title: '실패 분석 에이전트', body: <Markdown source={failureAgent} /> },
  { id: 'camera-e2e', title: '카메라 E2E는 어떻게 만들었나', body: <Markdown source={cameraE2E} /> },
  { id: 'limitations', title: '알려진 한계', body: <Markdown source={limitations} /> },
  { id: 'ai-disclosure', title: 'AI 사용 공개', body: <Markdown source={aiDisclosure} /> },
  {
    id: 'decisions',
    title: '결정 기록',
    body: (
      <>
        <ul>
          {t('decisions').split('|').map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
        <p className="note">저장소의 docs/decisions/ 에 전문이 있습니다.</p>
      </>
    ),
  },
  {
    id: 'data-source',
    title: '데이터 출처',
    body: (
      <>
        <p>
          <NuScenesAttribution />
        </p>
        <p className="note">
          Caesar et al., &ldquo;nuScenes: A multimodal dataset for autonomous driving&rdquo;, CVPR 2020. 시뮬레이터는 MetaDrive
          0.4.3, 변환은 ScenarioNet.
        </p>
      </>
    ),
  },
  {
    id: 'repo',
    title: '저장소',
    body: (
      <p>
        <a href="https://github.com/tnstjddlrl/av-eval-portfolio">github.com/tnstjddlrl/av-eval-portfolio</a> — 코드, 설계 문서,
        결정 기록, 원리 자료·예상 면접 질문
      </p>
    ),
  },
]

export default function About() {
  // 이 화면은 나중에 받는 코드 조각이라, 주소의 #섹션으로 바로 열면 브라우저가 스크롤할 때 아직 섹션이 없다 → 그린 뒤 직접 옮긴다
  useEffect(() => {
    const id = decodeURIComponent(window.location.hash.slice(1))
    if (id) document.getElementById(id)?.scrollIntoView()
  }, [])
  return (
    <article className="about">
      <h1>{t('about.title')}</h1>
      {/* 글이 길어(휴대폰에서 수십 화면) 맨 위에 목차를 둔다 */}
      <nav aria-label="목차" className="toc">
        <ul>
          {SECTIONS.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`}>{s.title}</a>
            </li>
          ))}
        </ul>
      </nav>
      {SECTIONS.map((s) => (
        <section key={s.id} id={s.id}>
          <h2>{s.title}</h2>
          {s.body}
        </section>
      ))}
    </article>
  )
}
