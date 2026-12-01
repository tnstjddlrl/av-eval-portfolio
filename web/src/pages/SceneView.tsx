import { useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { DENSITY_LABEL, isFailure, OUTCOME_LABEL, pct, SPLIT_LABEL, TEST_BADGE } from '../data/labels'
import { dataBase, DataLoadError, loadEpisode, loadIndex, loadMap } from '../data/load'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { Player } from '../player/Player'
import { Status } from '../ui/Status'

export default function SceneView() {
  const { sceneId = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const driver = params.get('driver') ?? 'v1'
  const [view, setView] = useState<'replay' | 'clip'>('replay')
  // 먼저 index.json에서 장면을 찾고, 없으면 파일을 받으러 가지 않고 not_found
  const state = useData(async () => {
    const index = await loadIndex()
    const scene = index.scenes.find((s) => s.scene_id === sceneId)
    if (!scene || !scene.results[driver]) throw new DataLoadError('not_found')
    const [map, ep] = await Promise.all([loadMap(sceneId), loadEpisode(driver, sceneId)])
    return { index, scene, map, ep }
  }, [sceneId, driver])
  return (
    <Status state={state}>
      {({ index, scene, map, ep }) => {
        const clip = index.clips.find((c) => c.scene_id === sceneId && c.driver === driver)
        const r = scene.results[driver]
        return (
          <>
            <h1>{sceneId}</h1>
            <p className="scene-meta">
              {SPLIT_LABEL[scene.split]} · 교통량 {DENSITY_LABEL[scene.density]} · 시드 {scene.seed}
              {scene.split === 'test' && <span className="test-badge">{TEST_BADGE}</span>}
            </p>
            <div className="toolbar">
              <span>{t('scene.driver')}</span>
              {index.drivers.map((d) => (
                <button
                  key={d.name}
                  type="button"
                  aria-pressed={d.name === driver}
                  onClick={() => setParams({ driver: d.name })}
                >
                  {d.label}
                </button>
              ))}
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
            <p className={`result ${isFailure(r.outcome) ? 'bad' : 'ok'}`}>
              {isFailure(r.outcome) ? '✕' : '✓'} {OUTCOME_LABEL[r.outcome]} · 경로 완주율 {pct(r.route_completion, 0)} ·{' '}
              {r.duration_s.toFixed(1)}초
            </p>
            {view === 'clip' && clip ? (
              <figure className="clip big">
                <video src={`${dataBase()}/${clip.path}`} controls muted playsInline preload="metadata" />
                <figcaption>MetaDrive가 직접 렌더링한 화면 (장면 마지막 최대 30초)</figcaption>
              </figure>
            ) : (
              <Player key={`${driver}-${sceneId}`} map={map} ep={ep} />
            )}
          </>
        )
      }}
    </Status>
  )
}
