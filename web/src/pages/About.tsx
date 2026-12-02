import aiDisclosure from '../content/ko/ai-disclosure.md?raw'
import evaluation from '../content/ko/evaluation-method.md?raw'
import failureAgent from '../content/ko/failure-agent.md?raw'
import limitations from '../content/ko/limitations.md?raw'
import mcapFoxglove from '../content/ko/mcap-foxglove.md?raw'
import runLedger from '../content/ko/run-ledger.md?raw'
import realScenes from '../content/ko/real-scenes.md?raw'
import v1 from '../content/ko/v1-lane-keeping.md?raw'
import v2 from '../content/ko/v2-frenet.md?raw'
import { t } from '../i18n'
import { NuScenesAttribution } from '../ui/Attribution'
import { Markdown } from '../ui/Markdown'

export default function About() {
  return (
    <article className="about">
      <h1>{t('about.title')}</h1>
      <section>
        <h2>v1 차선 유지</h2>
        <Markdown source={v1} />
      </section>
      <section>
        <h2>v2 차선 변경·회피</h2>
        <Markdown source={v2} />
      </section>
      <section>
        <h2>평가 방법</h2>
        <Markdown source={evaluation} />
      </section>
      <section>
        <h2>실제 도로 장면 평가</h2>
        <Markdown source={realScenes} />
      </section>
      <section>
        <h2>MCAP·Foxglove로 보기</h2>
        <Markdown source={mcapFoxglove} />
      </section>
      <section>
        <h2>실행·데이터 원장</h2>
        <Markdown source={runLedger} />
      </section>
      <section id="failure-agent">
        <h2>실패 분석 에이전트</h2>
        <Markdown source={failureAgent} />
      </section>
      <section>
        <h2>알려진 한계</h2>
        <Markdown source={limitations} />
      </section>
      <section>
        <h2>AI 사용 공개</h2>
        <Markdown source={aiDisclosure} />
      </section>
      <section>
        <h2>결정 기록</h2>
        <ul>
          {t('decisions').split('|').map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
        <p className="note">저장소의 docs/decisions/ 에 전문이 있습니다.</p>
      </section>
      <section id="data-source">
        <h2>데이터 출처</h2>
        <p>
          <NuScenesAttribution />
        </p>
        <p className="note">
          Caesar et al., &ldquo;nuScenes: A multimodal dataset for autonomous driving&rdquo;, CVPR 2020. 시뮬레이터는 MetaDrive
          0.4.3, 변환은 ScenarioNet.
        </p>
      </section>
      <section>
        <h2>저장소</h2>
        <p>
          <a href="https://github.com/tnstjddlrl/av-eval-portfolio">github.com/tnstjddlrl/av-eval-portfolio</a> — 코드, 설계 문서,
          결정 기록, 원리 자료·예상 면접 질문
        </p>
      </section>
    </article>
  )
}
