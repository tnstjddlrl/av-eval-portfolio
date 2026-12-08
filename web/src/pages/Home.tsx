import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import limitations from '../content/ko/limitations.md?raw'
import { clipCaption, DRIVER_ORDER, E2E, latestGroup, latestRealGroup, modularVsE2E, pct, pp, SPLIT_LABEL, TEACHER } from '../data/labels'
import { dataBase, loadEpisode, loadIndex, loadMap, loadScorecard } from '../data/load'
import type { IndexJson, ScoreGroup, ScorecardJson } from '../data/types'
import { type Async, useData } from '../data/useData'
import { t } from '../i18n'
import { Player, preloadScene3D } from '../player/Player'
import { NuScenesSourceLine } from '../ui/Attribution'
import { Status } from '../ui/Status'

function HeroPlayer({ sceneId, split, driver, label }: { sceneId: string; split: string; driver: string; label: string }) {
  const state = useData(() => Promise.all([loadMap(sceneId), loadEpisode(driver, sceneId)]), [sceneId, driver])
  return (
    <figure className="hero-player" data-testid="hero-player">
      <Status state={state}>{([map, ep]) => <Player map={map} ep={ep} autoplay loop showCharts={false} />}</Status>
      <figcaption className="note">{t('home.heroNote').replace('{split}', split).replace('{driver}', label)}</figcaption>
    </figure>
  )
}

/** 실제 도로 장면(nuScenes) 충돌률 칸 — 실제 장면 결과가 있을 때 둘째 칸 */
function RealNumber({ g, sc, labels }: { g: ScoreGroup; sc: ScorecardJson; labels: Record<string, string> }) {
  const imp = (sc.improvements ?? []).find((i) => i.driver === g.driver && i.split === g.split && i.suite === 'real')
  const rc = g.means.route_completion
  return (
    <div className="num" data-testid="key-number">
      <b>{pct(g.rates.crash.value)}</b>
      <span className="k">{t('home.realCrash')}</span>
      <span className="d">
        {labels[g.driver] ?? g.driver} · nuScenes {SPLIT_LABEL[g.split]} 장면 {g.n}개 · 95% 구간{' '}
        {pct(g.rates.crash.lo, 0)}~{pct(g.rates.crash.hi, 0)}
        {rc && ` · 경로 진행률 ${pct(rc.value)}`}
        {imp && ` · ${imp.previous} 대비 ${pp(imp.crash.value)}`}
      </span>
      <NuScenesSourceLine />
    </div>
  )
}

function KeyNumbers({ sc, labels }: { sc: ScorecardJson; labels: Record<string, string> }) {
  const g = latestGroup(sc)
  const real = latestRealGroup(sc)
  const limitLine = limitations.split('\n')[0]
  if (!g) return null
  const basis = `${labels[g.driver] ?? g.driver} · ${g.split === 'test' ? `시험용 장면 ${g.n}개` : `${t('home.devBasis')} · ${g.n}개`}`
  const imp = (sc.improvements ?? []).find((i) => i.driver === g.driver && i.split === g.split && (i.suite ?? 'pg') === 'pg')
  const blocked = sc.map_blocked?.[g.split]
  const rc = g.means.route_completion
  const blockedNote = blocked && blocked.scenes > 0 ? ` · 지도 결함으로 통과할 수 없는 ${blocked.scenes}장면 포함` : ''
  return (
    <section className="key-numbers" aria-label="핵심 숫자">
      <div className="num" data-testid="key-number">
        <b>{pct(g.rates.crash.value)}</b>
        <span className="k">{real ? t('home.pgCrash') : t('home.crash')}</span>
        <span className="d">
          {basis} · 95% 구간 {pct(g.rates.crash.lo, 0)}~{pct(g.rates.crash.hi, 0)}
          {imp && ` · ${imp.previous} 대비 ${pp(imp.crash.value)}`}
          {real && rc && ` · 완주율 ${pct(rc.value)}${blockedNote}`}
        </span>
      </div>
      {real ? <RealNumber g={real} sc={sc} labels={labels} /> : (
      <div className="num" data-testid="key-number">
        <b>{rc ? pct(rc.value) : '–'}</b>
        <span className="k">{t('home.completion')}</span>
        <span className="d">
          평균{rc ? ` · 95% 구간 ${pct(rc.lo, 0)}~${pct(rc.hi, 0)}` : ''}
          {imp && ` · ${imp.previous} 대비 ${pp(imp.route_completion.value)}`}
          {blockedNote}
        </span>
      </div>
      )}
      <div className="num limit" data-testid="key-number">
        <span className="k">{t('home.limit')}</span>
        <span className="d">{limitLine}</span>
      </div>
    </section>
  )
}

/** 모듈형(규칙 기반 v2, 선생님) vs 카메라 E2E(학생) — 같은 분할의 경로 완주율 한 줄 */
function ModularVsE2ELine({ sc, labels }: { sc: ScorecardJson; labels: Record<string, string> }) {
  const c = modularVsE2E(sc)
  if (!c) return null
  const v2 = labels[TEACHER] ?? TEACHER
  const e2e = labels[E2E] ?? E2E
  return (
    <p className="note vs-line" data-testid="modular-vs-e2e">
      <b>모듈형 vs E2E</b> · {SPLIT_LABEL[c.split]} 경로 완주율 {v2} vs {e2e}: 합성 장면 {pct(c.pg.v2)} vs {pct(c.pg.e2e)}
      {c.real && ` · 실제 도로 장면 ${pct(c.real.v2)} vs ${pct(c.real.e2e)}`} — 카메라 + 경로 안내만 보는 학생을 v2 1.0.0이 가르친
      teacher-student 증류(규칙 기반 teacher → 카메라 student) · <Link to="/scorecard">성적표</Link>
    </p>
  )
}

function Clips({ index }: { index: IndexJson }) {
  if (!index.clips.length) return null
  return (
    <section className="clips">
      <h2>{t('home.clipsTitle')}</h2>
      <p className="note">{t('home.clipsNote')}</p>
      <div className="clip-row">
        {index.clips.map((c) => (
          <figure key={`${c.driver}-${c.scene_id}`} className="clip" data-testid="clip">
            <video src={`${dataBase()}/${c.path}`} poster={c.poster && `${dataBase()}/${c.poster}`} muted loop playsInline controls
              preload="metadata" />
            <figcaption>
              <a href={`/scenes/${c.scene_id}?driver=${c.driver}`}>
                {clipCaption(c.reason, index.scenes.find((s) => s.scene_id === c.scene_id))}
              </a>{' '}
              · {c.scene_id}
            </figcaption>
          </figure>
        ))}
      </div>
    </section>
  )
}

/** 대표 장면을 고른 운전자: 그 장면 결과가 있는 가장 최신 내 버전 */
function heroDriver(index: IndexJson): string {
  const scene = index.scenes.find((s) => s.scene_id === index.hero_scene_id)
  return DRIVER_ORDER.find((d) => d !== 'reference' && scene?.results[d]) ?? 'v1'
}

/** 첫 화면 재생기 자리: 데이터를 기다리는 동안·실패했을 때도 같은 크기를 차지한다 */
function HeroSlot({ state }: { state: Async<[IndexJson, ScorecardJson]> }) {
  if (state.status !== 'ok') {
    return (
      <figure className="hero-player" data-testid="hero-player">
        <Status state={state}>{() => null}</Status>
      </figure>
    )
  }
  const [index] = state.data
  if (!index.hero_scene_id) return null
  const driver = heroDriver(index)
  return (
    <HeroPlayer
      sceneId={index.hero_scene_id}
      split={SPLIT_LABEL[index.scenes.find((s) => s.scene_id === index.hero_scene_id)?.split ?? 'dev']}
      driver={driver}
      label={index.drivers.find((d) => d.name === driver)?.label ?? driver}
    />
  )
}

export default function Home() {
  // three.js 청크는 목록 파일과 동시에 받기 시작한다 (데이터를 기다린 뒤 받으면 재생기가 늦게 뜬다)
  useEffect(() => {
    void preloadScene3D()
  }, [])
  const state = useData(() => Promise.all([loadIndex(), loadScorecard()]), [])
  return (
    <>
      {/* 제목·소개는 데이터가 필요 없으므로 바로 그린다 */}
      <section className="hero">
        <div className="hero-copy">
          <h1>{t('home.title')}</h1>
          <p className="sub">{t('home.sub')}</p>
        </div>
        <HeroSlot state={state} />
      </section>
      {state.status === 'ok' && (
        <>
          <KeyNumbers sc={state.data[1]} labels={Object.fromEntries(state.data[0].drivers.map((d) => [d.name, d.label]))} />
          <ModularVsE2ELine sc={state.data[1]} labels={Object.fromEntries(state.data[0].drivers.map((d) => [d.name, d.label]))} />
          <Clips index={state.data[0]} />
        </>
      )}
    </>
  )
}
