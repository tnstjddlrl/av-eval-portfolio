import { useMemo, useState } from 'react'

export interface Series {
  label: string
  xs: number[]
  ys: number[]
  /** CSS 색 (없으면 내 버전 색) */
  color?: string
}

interface Props {
  title: string
  series: Series[]
  unit: string
  cursorX: number
  digits?: number
}

const W = 600
const H = 140
const PAD = { l: 44, r: 40, t: 10, b: 22 }

/** 선 그래프(축 하나). 시리즈가 2개 이상이면 범례 + 끝점 직접 라벨. 재생 시각 커서 + 마우스를 올리면 그 시점 값. */
export function LineChart({ title, series, unit, cursorX, digits = 1 }: Props) {
  const [hover, setHover] = useState<number | null>(null)
  const all = series.filter((s) => s.xs.length > 0)
  const xs0 = all.flatMap((s) => s.xs)
  const ys0 = all.flatMap((s) => s.ys)
  const x0 = Math.min(...xs0, 0)
  let x1 = Math.max(...xs0, 0)
  if (!(x1 > x0)) x1 = x0 + 1
  let y0 = Math.min(...ys0)
  let y1 = Math.max(...ys0)
  if (!(y1 > y0)) {
    y0 -= 1
    y1 += 1
  }
  const sx = (x: number) => PAD.l + ((x - x0) / (x1 - x0)) * (W - PAD.l - PAD.r)
  const sy = (y: number) => H - PAD.b - ((y - y0) / (y1 - y0)) * (H - PAD.t - PAD.b)
  const paths = useMemo(
    () => all.map((s) => s.xs.map((x, i) => `${i ? 'L' : 'M'}${sx(x).toFixed(1)},${sy(s.ys[i]).toFixed(1)}`).join('')),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [series, x0, x1, y0, y1],
  )
  const nearest = (s: Series, px: number) => {
    let best = 0
    for (let i = 1; i < s.xs.length; i++) if (Math.abs(sx(s.xs[i]) - px) < Math.abs(sx(s.xs[best]) - px)) best = i
    return best
  }
  const grid = [y0, (y0 + y1) / 2, y1]
  const multi = all.length > 1
  return (
    <figure className="chart">
      <figcaption>
        {title}
        {multi && (
          <span className="legend" data-testid="chart-legend">
            {all.map((s) => (
              <span key={s.label} className="legend-item">
                <i style={{ background: s.color ?? 'var(--ego)' }} />
                {s.label}
              </span>
            ))}
          </span>
        )}
      </figcaption>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${title} 그래프 (${unit})`}
        onPointerMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect()
          setHover(((e.clientX - r.left) / r.width) * W)
        }}
        onPointerLeave={() => setHover(null)}
      >
        {grid.map((g) => (
          <g key={g}>
            <line className="grid" x1={PAD.l} x2={W - PAD.r} y1={sy(g)} y2={sy(g)} />
            <text className="tick" x={PAD.l - 6} y={sy(g) + 4} textAnchor="end">
              {g.toFixed(digits)}
            </text>
          </g>
        ))}
        {all.map((s, k) =>
          s.xs.length > 1 ? (
            <path key={s.label} className="series" d={paths[k]} style={{ stroke: s.color }} />
          ) : (
            <circle key={s.label} className="series-dot" cx={sx(s.xs[0])} cy={sy(s.ys[0])} r={4} style={{ fill: s.color }} />
          ),
        )}
        {multi &&
          all.map((s) => (
            <text key={`l-${s.label}`} className="direct-label" x={sx(s.xs[s.xs.length - 1]) + 4} y={sy(s.ys[s.ys.length - 1]) + 4}>
              {s.label}
            </text>
          ))}
        <line className="cursor" x1={sx(cursorX)} x2={sx(cursorX)} y1={PAD.t} y2={H - PAD.b} />
        {hover !== null && (
          <g className="hover">
            <line x1={hover} x2={hover} y1={PAD.t} y2={H - PAD.b} />
            {all.map((s, k) => {
              const i = nearest(s, hover)
              return (
                <g key={s.label}>
                  <circle cx={sx(s.xs[i])} cy={sy(s.ys[i])} r={4} style={{ fill: s.color }} />
                  <text x={Math.min(sx(s.xs[i]) + 8, W - 150)} y={PAD.t + 12 + k * 14}>
                    {multi ? `${s.label} ` : ''}
                    {s.xs[i].toFixed(1)}초 · {s.ys[i].toFixed(digits)} {unit}
                  </text>
                </g>
              )
            })}
          </g>
        )}
        <text className="tick" x={PAD.l} y={H - 4}>{x0.toFixed(0)}초</text>
        <text className="tick" x={W - PAD.r} y={H - 4} textAnchor="end">{x1.toFixed(0)}초</text>
      </svg>
    </figure>
  )
}
