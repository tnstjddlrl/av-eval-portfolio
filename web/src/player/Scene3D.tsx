import { MapControls } from '@react-three/drei'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useLayoutEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import type { AgentPose, Pose } from '../data/pose'
import type { MapJson } from '../data/types'
import { carBoxes, followTarget } from './scene-math'

// 좌표 매핑: 시뮬레이터 (x, y) → three.js (x, 0, -y). 위에서 내려다보면 +y가 화면 위쪽(오른쪽 통행 유지).
const toV = (x: number, y: number, h = 0) => new THREE.Vector3(x, h, -y)

function cssVar(name: string, fallback: string): string {
  if (typeof window === 'undefined') return fallback
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback
}

function MapLines({ map }: { map: MapJson }) {
  const geos = useMemo(() => {
    const byKind: Record<string, number[]> = { solid: [], broken: [], edge: [] }
    for (const ln of map.lines) {
      const arr = byKind[ln.kind]
      for (let i = 1; i < ln.pts.length; i++) {
        const [ax, ay] = ln.pts[i - 1]
        const [bx, by] = ln.pts[i]
        arr.push(ax, 0, -ay, bx, 0, -by)
      }
    }
    return Object.entries(byKind).map(([kind, arr]) => {
      const g = new THREE.BufferGeometry()
      g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3))
      return { kind, g }
    })
  }, [map])
  const color = { solid: cssVar('--map-solid', '#9a9a94'), broken: cssVar('--map-broken', '#b8b8b2'), edge: cssVar('--map-edge', '#5c5c57') }
  return (
    <>
      {geos.map(({ kind, g }) => (
        <lineSegments key={kind} geometry={g}>
          <lineBasicMaterial color={color[kind as keyof typeof color]} />
        </lineSegments>
      ))}
    </>
  )
}

/** capacity = 장면 전체에서 동시에 그려질 수 있는 최대 물체 수(maxOthers) — 한 번만 할당하고 count만 바꾼다 */
function Others({ others, capacity }: { others: AgentPose[]; capacity: number }) {
  const ref = useRef<THREE.InstancedMesh>(null)
  const tmp = useMemo(() => new THREE.Object3D(), [])
  // 종류 코드별 색: 0 차량, 1 보행자·2 자전거, 3 정지 물체 (실제 장면에만 차량 아닌 물체가 있음)
  const palette = useMemo(() => {
    const person = new THREE.Color(cssVar('--person', '#0b4f4a'))
    return [new THREE.Color(cssVar('--vehicle', '#8d8d87')), person, person, new THREE.Color(cssVar('--object', '#3f3f3a'))]
  }, [])
  // 색 버퍼를 처음부터 만들어 둔다: 물체가 0개로 시작하면 instanceColor 없이 셰이더가 만들어지고,
  // 첫 물체가 나타날 때 셰이더를 다시 컴파일하느라 재생이 한 번 멈춘다(휴대폰에서 약 0.1초).
  useLayoutEffect(() => {
    const m = ref.current
    if (!m) return
    for (let i = 0; i < m.instanceMatrix.count; i++) m.setColorAt(i, palette[0])
  }, [capacity, palette])
  useLayoutEffect(() => {
    const m = ref.current
    if (!m) return
    const n = Math.min(others.length, m.instanceMatrix.count)
    others.slice(0, n).forEach((o, i) => {
      tmp.position.copy(toV(o.x, o.y, 0.5))
      tmp.rotation.set(0, o.heading, 0)
      tmp.scale.set(o.length, 1, o.width)
      tmp.updateMatrix()
      m.setMatrixAt(i, tmp.matrix)
      m.setColorAt(i, palette[o.kind] ?? palette[0])
    })
    m.count = n
    m.instanceMatrix.needsUpdate = true
    if (m.instanceColor) m.instanceColor.needsUpdate = true
  }, [others, tmp, palette])
  return (
    // frustumCulled=false: InstancedMesh의 경계 구는 처음 한 번만 계산되어, 차들이 처음 위치에서 멀어지면 화면 밖으로 잘못 잘린다.
    // 물체가 많아야 130여 개(실제 도로 장면 최대)라 늘 그려도 비용이 작고, 처음부터 그려지므로 셰이더도 첫 프레임에 컴파일된다.
    <instancedMesh ref={ref} args={[undefined, undefined, Math.max(1, capacity)]} key={capacity} frustumCulled={false}>
      <boxGeometry args={[1, 1, 1]} />
      <meshBasicMaterial color="#ffffff" />
    </instancedMesh>
  )
}

function Follow({ target, enabled, controls }: { target: Pose; enabled: boolean; controls: React.RefObject<unknown> }) {
  const { camera, size } = useThree()
  useFrame(() => {
    if (!enabled) return
    // 정사영 카메라에서 보이는 폭·높이(m) = 화면 크기(px) / zoom. 진행 방향으로 보이는 길이의 일정 비율만큼 앞을 가운데에 둔다.
    const c0 = followTarget(target, size.width / camera.zoom, size.height / camera.zoom)
    camera.position.set(c0.x, 100, -c0.y)
    const c = controls.current as { target?: THREE.Vector3; update?: () => void } | null
    c?.target?.set(c0.x, 0, -c0.y)
    c?.update?.()
  })
  return null
}

/** 차 한 대 (내 차·비교 운전자 공통 모양): 몸체 색 + 진한 앞머리. 그룹 안에서 +x가 앞 */
function Car({ pose, y, height, color, nose, opacity = 1 }: { pose: Pose; y: number; height: number; color: string; nose: string; opacity?: number }) {
  const t = opacity < 1
  return (
    <group position={toV(pose.x, pose.y, y)} rotation={[0, pose.heading, 0]}>
      {carBoxes(height).map((b, i) => (
        <mesh key={i} position={b.position}>
          <boxGeometry args={b.size} />
          <meshBasicMaterial color={i === 0 ? color : nose} transparent={t} opacity={opacity} />
        </mesh>
      ))}
    </group>
  )
}

export interface Scene3DProps {
  map: MapJson
  ego: Pose
  others: AgentPose[]
  /** 주변 물체 버퍼 크기 (maxOthers) */
  capacity: number
  plan: [number, number][] | null
  /** 비교 운전자의 내 차·계획 경로 (비교 색, 반투명) */
  ghost?: { pose: Pose; plan: [number, number][] | null }
  follow: boolean
  onUserMove: () => void
}

function planGeometry(plan: [number, number][] | null | undefined): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry()
  if (plan && plan.length > 1) g.setFromPoints(plan.map(([x, y]) => toV(x, y, 0.2)))
  return g
}

export default function Scene3D({ map, ego, others, capacity, plan, ghost, follow, onUserMove }: Scene3DProps) {
  const controls = useRef(null)
  const planGeo = useMemo(() => planGeometry(plan), [plan])
  const ghostPlanGeo = useMemo(() => planGeometry(ghost?.plan), [ghost?.plan])
  const accent = cssVar('--accent', '#2f5bd3')
  const compareColor = cssVar('--compare', '#b45309')
  const ink = cssVar('--ink', '#22272b')
  return (
    <Canvas orthographic camera={{ zoom: 7, position: [ego.x, 100, -ego.y], up: [0, 0, -1], near: 0.1, far: 1000 }} dpr={[1, 2]}>
      <color attach="background" args={[cssVar('--map-bg', '#9ca19b')]} />
      <MapControls ref={controls} enableRotate={false} screenSpacePanning onStart={onUserMove} />
      <Follow target={ego} enabled={follow} controls={controls} />
      <MapLines map={map} />
      <Others others={others} capacity={capacity} />
      {/* 내 차가 비교 운전자 차와 겹치면 내 차가 위에 보이게 조금 높게 */}
      <Car pose={ego} y={0.6} height={1.2} color={accent} nose={ink} />
      <line>
        <primitive object={planGeo} attach="geometry" />
        <lineBasicMaterial color={accent} />
      </line>
      {ghost && (
        <>
          <Car pose={ghost.pose} y={0.55} height={1.1} color={compareColor} nose={ink} opacity={0.85} />
          <line>
            <primitive object={ghostPlanGeo} attach="geometry" />
            <lineBasicMaterial color={compareColor} />
          </line>
        </>
      )}
    </Canvas>
  )
}
