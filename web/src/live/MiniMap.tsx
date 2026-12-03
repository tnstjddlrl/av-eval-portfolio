// 카드용 위에서 본 작은 지도(SVG): 내 차를 가운데에 두고 100m × 75m. WebGL이 없어도 그려진다.
import { memo, useMemo } from 'react'
import type { MapJson } from '../data/types'
import type { RunView } from './state'

const W = 100
const H = 75
const DEG = 180 / Math.PI

function linesPath(map: MapJson): Record<string, string> {
  const out: Record<string, string[]> = { solid: [], broken: [], edge: [] }
  for (const ln of map.lines) {
    if (ln.pts.length < 2) continue
    out[ln.kind]?.push('M' + ln.pts.map(([x, y]) => `${x.toFixed(1)} ${(-y).toFixed(1)}`).join('L'))
  }
  return Object.fromEntries(Object.entries(out).map(([k, v]) => [k, v.join('')]))
}

const MapLines = memo(function MapLines({ map }: { map: MapJson }) {
  const d = useMemo(() => linesPath(map), [map])
  return (
    <>
      <path className="mm-edge" d={d.edge} />
      <path className="mm-solid" d={d.solid} />
      <path className="mm-broken" d={d.broken} />
    </>
  )
})

export function MiniMap({ run, big = false }: { run: RunView; big?: boolean }) {
  const n = run.frames.t.length
  const ego = n ? run.frames.ego[n - 1] : null
  const others = n ? run.frames.others[n - 1] : []
  const plan = n ? run.frames.plan[n - 1] : null
  const [ex, ey] = ego ? [ego[0], ego[1]] : [0, 0]
  return (
    <svg className={big ? 'minimap big' : 'minimap'} viewBox={`${-W / 2} ${-H / 2} ${W} ${H}`} role="img" aria-label={`#${run.run + 1} 위에서 본 지도`}>
      <g transform={`translate(${(-ex).toFixed(2)} ${ey.toFixed(2)})`}>
        {run.map && <MapLines map={run.map} />}
        {plan && <polyline className="mm-plan" points={plan.map(([x, y]) => `${x},${-y}`).join(' ')} />}
        {others.map((o) => (
          <rect
            key={o[0]}
            className={o[7] ? 'mm-other mm-person' : 'mm-other'}
            x={-o[4] / 2}
            y={-o[5] / 2}
            width={o[4]}
            height={o[5]}
            transform={`translate(${o[1]} ${-o[2]}) rotate(${(-o[3] * DEG).toFixed(1)})`}
          />
        ))}
        {ego && (
          <g transform={`translate(${ex} ${-ey}) rotate(${(-ego[2] * DEG).toFixed(1)})`}>
            <rect className="mm-ego" x={-2.3} y={-0.95} width={4.6} height={1.9} />
            <rect className="mm-nose" x={1.2} y={-0.8} width={1.1} height={1.6} />
          </g>
        )}
      </g>
    </svg>
  )
}
