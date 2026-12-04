import { useEffect, useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import {
  BLOCK_LABEL, DENSITY_LABEL, DRIVER_ORDER, E2E, isFailure, LOCATION_LABEL, OUTCOME_LABEL, pct, REAL_OUT_OF_ROAD, REAL_TIMEOUT,
  SPLIT_LABEL, TEACHER, TEST_BADGE,
} from '../data/labels'
import { dataBase, DataLoadError, loadEpisode, loadIndex, loadMap } from '../data/load'
import type { EpisodeJson, SceneResult } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { McapButton } from '../mcap/McapButton'
import { CameraVideo } from '../player/CameraVideo'
import { Player, preloadScene3D } from '../player/Player'
import { NuScenesAttribution } from '../ui/Attribution'
import { Status } from '../ui/Status'

const outcomeLabel = (r: SceneResult, real: boolean) =>
  !real ? OUTCOME_LABEL[r.outcome] : r.outcome === 'out_of_road' ? REAL_OUT_OF_ROAD
    : r.outcome === 'timeout' ? REAL_TIMEOUT : OUTCOME_LABEL[r.outcome]

/** 결과 줄과 MCAP 결과 메시지에 같은 문구: 결과 라벨 + 실패 유형 */
const outcomeText = (r: SceneResult, real: boolean) => `${outcomeLabel(r, real)}${r.failure ? ` · ${r.failure.kind}` : ''}`

function ResultLine({ label, r, real }: { label: string; r: SceneResult; real: boolean }) {
  const outcome = outcomeLabel(r, real)
  const where = r.failure?.block ? ` · ${BLOCK_LABEL[r.failure.block] ?? r.failure.block}` : ''
  return (
    <p className={`result ${isFailure(r.outcome) ? 'bad' : 'ok'}`}>
      {isFailure(r.outcome) ? '✕' : '✓'} {label}: {outcome}
      {r.failure && ` · ${r.failure.kind}${where}`} · 경로 완주율{' '}
      {pct(r.route_completion, 0)} · {r.duration_s.toFixed(1)}초
    </p>
  )
}

/** 차량이 아닌 주변 물체(보행자·자전거·정지 물체)가 한 번이라도 있는 에피소드인지 */
function hasNonVehicle(ep: EpisodeJson): boolean {
  return ep.frames.others.some((rows) => rows?.some((r) => (r[7] ?? 0) !== 0))
}

function KindLegend() {
  return (
    <p className="legend kind-legend" aria-label="주변 물체 범례">
      <span className="legend-item"><i className="sw person" />보행자·자전거</span>
      <span className="legend-item"><i className="sw object" />정지 물체</span>
    </p>
  )
}

export default function SceneView() {
  const { sceneId = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const [view, setView] = useState<'replay' | 'clip'>('replay')
  const startT = Math.max(0, Number(params.get('t')) || 0) // 실패 분석 근거 링크의 시각
  useEffect(() => {
    void preloadScene3D() // 장면 파일과 동시에 three.js 청크를 받는다
  }, [])
  // 먼저 index.json에서 장면을 찾고, 없으면 파일을 받으러 가지 않고 not_found
  const state = useData(async () => {
    const index = await loadIndex()
    const scene = index.scenes.find((s) => s.scene_id === sceneId)
    if (!scene) throw new DataLoadError('not_found')
    const driver = params.get('driver') ?? DRIVER_ORDER.find((d) => scene.results[d]) ?? Object.keys(scene.results)[0]
    if (!scene.results[driver]) throw new DataLoadError('not_found')
    // E2E 학생을 볼 때는 선생님 v2와 겹쳐 보는 것이 기본이다(주소에 compare=none이면 비교 없음)
    const raw = params.get('compare')
    const compare = raw === null ? (driver === E2E && scene.results[TEACHER] ? TEACHER : null) : raw === 'none' ? null : raw
    const compareOk = !!compare && compare !== driver && !!scene.results[compare]
    const [map, ep, cep] = await Promise.all([
      loadMap(sceneId),
      loadEpisode(driver, sceneId),
      compareOk ? loadEpisode(compare!, sceneId) : Promise.resolve(null),
    ])
    return { index, scene, driver, compare, map, ep, cep }
  }, [sceneId, params.toString()])
  return (
    <Status state={state}>
      {({ index, scene, driver, compare, map, ep, cep }) => {
        const labels = Object.fromEntries(index.drivers.map((d) => [d.name, d.label]))
        const clip = index.clips.find((c) => c.scene_id === sceneId && c.driver === driver)
        const camera = index.camera?.[driver]?.[sceneId]
        const rawCompare = params.get('compare')
        const real = scene.density === 'real'
        // 이 장면에 결과가 있는 운전자만 (합성 장면에 '실제 운전자'가 늘 비활성으로 보이지 않게 — 최종 검토)
        // 순서는 DRIVER_ORDER(최신 내 버전 → E2E 학생 → 이전 버전 → 참고선 → 실제 운전자), 모르는 운전자는 뒤에
        const rank = (name: string) => (DRIVER_ORDER.indexOf(name) + 99) % 99
        const drivers = index.drivers.filter((d) => scene.results[d.name]).sort((a, b) => rank(a.name) - rank(b.name))
        const set = (next: Record<string, string | null>) => {
          const p = new URLSearchParams(params)
          for (const [k, v] of Object.entries(next)) {
            if (v) p.set(k, v)
            else p.delete(k)
          }
          setParams(p)
        }
        return (
          <>
            <h1>{sceneId}</h1>
            <p className="scene-meta">
              {real ? (
                <>
                  {SPLIT_LABEL[scene.split]} · {DENSITY_LABEL.real} ·{' '}
                  {LOCATION_LABEL[scene.location ?? ''] ?? scene.location} · nuScenes {scene.source_scene}
                </>
              ) : (
                <>
                  {SPLIT_LABEL[scene.split]} · 교통량 {DENSITY_LABEL[scene.density]} · 시드 {scene.seed}
                </>
              )}
              {scene.split === 'test' && <span className="test-badge">{TEST_BADGE}</span>}
            </p>
            {real && (
              <p className="note" role="note">
                {t('scene.realNote')}{' '}
                <small className="attribution">
                  <NuScenesAttribution />
                </small>
              </p>
            )}
            {scene.map_blocked && (
              <p className="note map-blocked" role="note">
                {t('scene.mapBlocked')}
              </p>
            )}
            <div className="toolbar">
              <span>{t('scene.driver')}</span>
              {drivers.map((d) => (
                <button key={d.name} type="button" aria-pressed={d.name === driver}
                  onClick={() => set({ driver: d.name, compare: rawCompare === d.name ? null : rawCompare })}>
                  {d.label}
                </button>
              ))}
              <span className="sep" />
              <label className="compare-select">
                {t('scene.compare')}
                <select value={compare ?? 'none'} onChange={(e) => set({ compare: e.target.value })}>
                  <option value="none">{t('scene.compareNone')}</option>
                  {drivers.filter((d) => d.name !== driver).map((d) => (
                    <option key={d.name} value={d.name}>{d.label}</option>
                  ))}
                </select>
              </label>
              <span className="sep" />
              <McapButton
                onBuild={async () => {
                  const { downloadEpisodeMcap } = await import('../mcap/download')
                  await downloadEpisodeMcap(ep, map, {
                    sceneId, driver, driverLabel: labels[driver] ?? driver, outcomeText: outcomeText(scene.results[driver], real),
                  })
                }}
              />
              {clip && (
                <>
                  <span className="sep" />
                  <button type="button" aria-pressed={view === 'replay'} onClick={() => setView('replay')}>
                    {t('scene.replay')}
                  </button>
                  <button type="button" aria-pressed={view === 'clip'} onClick={() => setView('clip')}>
                    {t('scene.clip')}
                  </button>
                </>
              )}
            </div>
            <ResultLine label={labels[driver] ?? driver} r={scene.results[driver]} real={real} />
            {compare && compare !== driver && (scene.results[compare] ? (
              <ResultLine label={labels[compare] ?? compare} r={scene.results[compare]} real={real} />
            ) : (
              <p className="note" role="note">{labels[compare] ?? compare}: {t('scene.compareMissing')}</p>
            ))}
            {view === 'clip' && clip ? (
              <figure className="clip big">
                <video src={`${dataBase()}/${clip.path}`} poster={clip.poster && `${dataBase()}/${clip.poster}`} controls muted playsInline
                  preload="metadata" />
                <figcaption>MetaDrive가 직접 렌더링한 화면 (장면 마지막 최대 30초)</figcaption>
              </figure>
            ) : (
              <Player
                key={`${driver}-${compare}-${sceneId}`}
                map={map}
                ep={ep}
                label={driver}
                startT={startT}
                compare={cep ? { ep: cep, label: compare! } : undefined}
                side={camera ? (c) => <CameraVideo src={`${dataBase()}/${camera}`} t={c.t} playing={c.playing} rate={c.rate} /> : undefined}
              />
            )}
            {view !== 'clip' && driver === E2E && (
              <p className="note camera-note" role="note">{t(camera ? 'camera.note' : 'camera.missing')}</p>
            )}
            {view !== 'clip' && hasNonVehicle(ep) && <KindLegend />}
          </>
        )
      }}
    </Status>
  )
}
