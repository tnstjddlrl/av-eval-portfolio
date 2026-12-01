import { useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { BLOCK_LABEL, DENSITY_LABEL, DRIVER_ORDER, isFailure, OUTCOME_LABEL, pct, SPLIT_LABEL, TEST_BADGE } from '../data/labels'
import { dataBase, DataLoadError, loadEpisode, loadIndex, loadMap } from '../data/load'
import type { SceneResult } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { Player } from '../player/Player'
import { Status } from '../ui/Status'

function ResultLine({ label, r }: { label: string; r: SceneResult }) {
  return (
    <p className={`result ${isFailure(r.outcome) ? 'bad' : 'ok'}`}>
      {isFailure(r.outcome) ? '✕' : '✓'} {label}: {OUTCOME_LABEL[r.outcome]}
      {r.failure && ` · ${r.failure.kind} · ${BLOCK_LABEL[r.failure.block] ?? r.failure.block}`} · 경로 완주율{' '}
      {pct(r.route_completion, 0)} · {r.duration_s.toFixed(1)}초
    </p>
  )
}

export default function SceneView() {
  const { sceneId = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const [view, setView] = useState<'replay' | 'clip'>('replay')
  // 먼저 index.json에서 장면을 찾고, 없으면 파일을 받으러 가지 않고 not_found
  const state = useData(async () => {
    const index = await loadIndex()
    const scene = index.scenes.find((s) => s.scene_id === sceneId)
    if (!scene) throw new DataLoadError('not_found')
    const driver = params.get('driver') ?? DRIVER_ORDER.find((d) => scene.results[d]) ?? Object.keys(scene.results)[0]
    if (!scene.results[driver]) throw new DataLoadError('not_found')
    const compare = params.get('compare')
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
              {SPLIT_LABEL[scene.split]} · 교통량 {DENSITY_LABEL[scene.density]} · 시드 {scene.seed}
              {scene.split === 'test' && <span className="test-badge">{TEST_BADGE}</span>}
            </p>
            {scene.map_blocked && (
              <p className="note map-blocked" role="note">
                {t('scene.mapBlocked')}
              </p>
            )}
            <div className="toolbar">
              <span>{t('scene.driver')}</span>
              {index.drivers.map((d) => (
                <button key={d.name} type="button" aria-pressed={d.name === driver} disabled={!scene.results[d.name]}
                  onClick={() => set({ driver: d.name, compare: compare === d.name ? null : compare })}>
                  {d.label}
                </button>
              ))}
              <span className="sep" />
              <label className="compare-select">
                {t('scene.compare')}
                <select value={compare ?? ''} onChange={(e) => set({ compare: e.target.value || null })}>
                  <option value="">{t('scene.compareNone')}</option>
                  {index.drivers.filter((d) => d.name !== driver).map((d) => (
                    <option key={d.name} value={d.name}>{d.label}</option>
                  ))}
                </select>
              </label>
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
            <ResultLine label={labels[driver] ?? driver} r={scene.results[driver]} />
            {compare && compare !== driver && (scene.results[compare] ? (
              <ResultLine label={labels[compare] ?? compare} r={scene.results[compare]} />
            ) : (
              <p className="note" role="note">{labels[compare] ?? compare}: {t('scene.compareMissing')}</p>
            ))}
            {view === 'clip' && clip ? (
              <figure className="clip big">
                <video src={`${dataBase()}/${clip.path}`} controls muted playsInline preload="metadata" />
                <figcaption>MetaDrive가 직접 렌더링한 화면 (장면 마지막 최대 30초)</figcaption>
              </figure>
            ) : (
              <Player
                key={`${driver}-${compare}-${sceneId}`}
                map={map}
                ep={ep}
                label={driver}
                compare={cep ? { ep: cep, label: compare! } : undefined}
              />
            )}
          </>
        )
      }}
    </Status>
  )
}
