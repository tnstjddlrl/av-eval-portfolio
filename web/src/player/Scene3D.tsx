import { MapControls } from '@react-three/drei'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useLayoutEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import type { AgentPose, Pose } from '../data/pose'
import type { MapJson } from '../data/types'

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

function Others({ others }: { others: AgentPose[] }) {
  const ref = useRef<THREE.InstancedMesh>(null)
  const max = Math.max(1, others.length)
  const tmp = useMemo(() => new THREE.Object3D(), [])
  // 종류 코드별 색: 0 차량, 1 보행자·2 자전거, 3 정지 물체 (실제 장면에만 차량 아닌 물체가 있음)
  const palette = useMemo(() => {
    const person = new THREE.Color(cssVar('--person', '#0b4f4a'))
    return [new THREE.Color(cssVar('--vehicle', '#8d8d87')), person, person, new THREE.Color(cssVar('--object', '#3f3f3a'))]
  }, [])
  useLayoutEffect(() => {
    const m = ref.current
    if (!m) return
    others.forEach((o, i) => {
      tmp.position.copy(toV(o.x, o.y, 0.5))
      tmp.rotation.set(0, o.heading, 0)
      tmp.scale.set(o.length, 1, o.width)
      tmp.updateMatrix()
      m.setMatrixAt(i, tmp.matrix)
      m.setColorAt(i, palette[o.kind] ?? palette[0])
    })
    m.count = others.length
    m.instanceMatrix.needsUpdate = true
    if (m.instanceColor) m.instanceColor.needsUpdate = true
  }, [others, tmp, palette])
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, max]} key={max}>
      <boxGeometry args={[1, 1, 1]} />
      <meshBasicMaterial color="#ffffff" />
    </instancedMesh>
  )
}

function Follow({ target, enabled, controls }: { target: Pose; enabled: boolean; controls: React.RefObject<unknown> }) {
  const { camera } = useThree()
  useFrame(() => {
    if (!enabled) return
    camera.position.set(target.x, 100, -target.y)
    const c = controls.current as { target?: THREE.Vector3; update?: () => void } | null
    c?.target?.set(target.x, 0, -target.y)
    c?.update?.()
  })
  return null
}

export interface Scene3DProps {
  map: MapJson
  ego: Pose
  others: AgentPose[]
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

export default function Scene3D({ map, ego, others, plan, ghost, follow, onUserMove }: Scene3DProps) {
  const controls = useRef(null)
  const planGeo = useMemo(() => planGeometry(plan), [plan])
  const ghostPlanGeo = useMemo(() => planGeometry(ghost?.plan), [ghost?.plan])
  const accent = cssVar('--accent', '#2f5bd3')
  const compareColor = cssVar('--compare', '#b45309')
  return (
    <Canvas orthographic camera={{ zoom: 7, position: [ego.x, 100, -ego.y], up: [0, 0, -1], near: 0.1, far: 1000 }} dpr={[1, 2]}>
      <color attach="background" args={[cssVar('--map-bg', '#9ca19b')]} />
      <MapControls ref={controls} enableRotate={false} screenSpacePanning onStart={onUserMove} />
      <Follow target={ego} enabled={follow} controls={controls} />
      <MapLines map={map} />
      <Others others={others} />
      <mesh position={toV(ego.x, ego.y, 0.6)} rotation={[0, ego.heading, 0]}>
        <boxGeometry args={[4.6, 1.2, 1.9]} />
        <meshBasicMaterial color={accent} />
      </mesh>
      <line>
        <primitive object={planGeo} attach="geometry" />
        <lineBasicMaterial color={accent} />
      </line>
      {ghost && (
        <>
          <mesh position={toV(ghost.pose.x, ghost.pose.y, 0.55)} rotation={[0, ghost.pose.heading, 0]}>
            <boxGeometry args={[4.6, 1.1, 1.9]} />
            <meshBasicMaterial color={compareColor} transparent opacity={0.85} />
          </mesh>
          <line>
            <primitive object={ghostPlanGeo} attach="geometry" />
            <lineBasicMaterial color={compareColor} />
          </line>
        </>
      )}
    </Canvas>
  )
}
