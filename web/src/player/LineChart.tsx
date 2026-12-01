import { useState } from 'react'

interface Props {
  title: string
  xs: number[]
  ys: number[]
  unit: string
  cursorX: number
  digits?: number
}

const W = 600
const H = 140
const PAD = { l: 44, r: 12, t: 10, b: 22 }

/** 시리즈 하나짜리 선 그래프(축 하나). 재생 시각 커서 + 마우스를 올리면 그 시점 값. */
export function LineChart({ title, xs, ys, unit, cursorX, digits = 1 }: Props) {
  const [hover, setHover] = useState<number | null>(null)
  const x0 = xs[0] ?? 0
  const x1 = xs.length > 1 ? xs[xs.length - 1] : x0 + 1
  let y0 = Math.min(...ys)
  let y1 = Math.max(...ys)
  if (!(y1 > y0)) {
    y0 -= 1
    y1 += 1
  }
  const sx = (x: number) => PAD.l + ((x - x0) / (x1 - x0)) * (W - PAD.l - PAD.r)
  const sy = (y: number) => H - PAD.b - ((y - y0) / (y1 - y0)) * (H - PAD.t - PAD.b)
  const d = xs.map((x, i) => `${i ? 'L' : 'M'}${sx(x).toFixed(1)},${sy(ys[i]).toFixed(1)}`).join('')
  const nearest = (px: number) => {
    let best = 0
    for (let i = 1; i < xs.length; i++) if (Math.abs(sx(xs[i]) - px) < Math.abs(sx(xs[best]) - px)) best = i
    return best
  }
  const hi = hover === null ? null : nearest(hover)
  const grid = [y0, (y0 + y1) / 2, y1]
  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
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
        {xs.length > 1 ? <path className="series" d={d} /> : <circle className="series-dot" cx={sx(x0)} cy={sy(ys[0] ?? 0)} r={4} />}
        <line className="cursor" x1={sx(cursorX)} x2={sx(cursorX)} y1={PAD.t} y2={H - PAD.b} />
        {hi !== null && (
          <g className="hover">
            <line x1={sx(xs[hi])} x2={sx(xs[hi])} y1={PAD.t} y2={H - PAD.b} />
            <circle cx={sx(xs[hi])} cy={sy(ys[hi])} r={4} />
            <text x={Math.min(sx(xs[hi]) + 8, W - 120)} y={PAD.t + 12}>
              {xs[hi].toFixed(1)}초 · {ys[hi].toFixed(digits)} {unit}
            </text>
          </g>
        )}
        <text className="tick" x={PAD.l} y={H - 4}>{x0.toFixed(0)}초</text>
        <text className="tick" x={W - PAD.r} y={H - 4} textAnchor="end">{x1.toFixed(0)}초</text>
      </svg>
    </figure>
  )
}
