import { expect, test } from 'vitest'
import { commitLink, datasetLabel, groupLineage, modelLabel, originLabel, runDate } from './lineage'
import type { LineageJson } from './types'

const run = (commit: string) => ({
  origin: 'reconstructed' as const, started_at: '2026-12-01T10:00:00+00:00', finished_at: '2026-12-01T11:00:00+00:00',
  driver: 'v2', driver_version: '1.0.0', code_commit: commit, metadrive_version: '0.4.3', scene_set_id: 'ss-1', dataset_id: 'ds-pg-0.4.3',
})
const LIN: LineageJson = {
  schema: 'avp.lineage/1',
  groups: { 'v2|test|mid': [{ run: 1, episodes: 1 }, { run: 2, episodes: 1 }] },
  runs: { '1': run('abc1234'), '2': run('def5678') },
  scene_sets: { 'ss-1': { suite: 'pg', split: 'test', n: 2, description: '시험용 합성 장면 2개 (교통량 중간)' } },
  datasets: { 'ds-pg-0.4.3': { kind: 'metadrive-pg', version: '0.4.3', detail: {} } },
  unrecorded: 0,
}

test('커밋 링크: 16진수·dirty·그 밖', () => { // Review Focus 3
  expect(commitLink('0f08932').href).toBe('https://github.com/tnstjddlrl/av-eval-portfolio/commit/0f08932')
  expect(commitLink('0f08932-dirty')).toMatchObject({ href: 'https://github.com/tnstjddlrl/av-eval-portfolio/commit/0f08932', dirty: true, label: '0f08932' })
  expect(commitLink('fixture').href).toBeNull()
})

test('그룹 계보는 실행마다 에피소드 수와 함께', () => {
  const rows = groupLineage(LIN, 'v2', 'test', 'mid')
  expect(rows.map((r) => [r.run.id, r.episodes])).toEqual([[1, 1], [2, 1]])
  expect(rows[0].sceneSet?.description).toBe('시험용 합성 장면 2개 (교통량 중간)')
  expect(groupLineage(LIN, 'v1', 'test', 'mid')).toEqual([])
})

test('출처·데이터 라벨', () => {
  expect(originLabel('reconstructed')).toBe('결과 파일 정보로 재구성(원장 도입 전)')
  expect(originLabel('recorded')).toBe('실행 기록')
  expect(datasetLabel({ kind: 'metadrive-pg', version: '0.4.3', detail: {} })).toBe('MetaDrive 0.4.3 합성 지도')
  expect(datasetLabel({ kind: 'nuscenes', version: 'v1.0-trainval', detail: { rule: 'nuScenes 공식 val 전부(이름순)' } }))
    .toBe('nuScenes v1.0-trainval · nuScenes 공식 val 전부(이름순)')
})

test('실행 날짜는 한국 시각, 재구성이면 파일 수정 시각이라고 밝힌다', () => { // 최종 검토
  const base = { ...run('abc1234'), finished_at: '2026-12-01T20:00:00+00:00' }
  expect(runDate({ ...base, origin: 'reconstructed' })).toBe('2026-12-02 (파일 수정 시각)')
  expect(runDate({ ...base, origin: 'recorded' })).toBe('2026-12-02')
})

test('학습 모델 운전자의 실행에는 모델 id와 학습 데이터 id를 붙인다', () => { // 최종 검토(작업 11) Important 3
  expect(modelLabel({ ...run('abc1234'), driver: 'e2e', model: 'e2e-1.0.0.onnx@4afd9ce0c2cb', train_data: '4159a1be2298' }))
    .toBe('모델 e2e-1.0.0.onnx@4afd9ce0c2cb · 학습 데이터 4159a1be2298')
  expect(modelLabel({ ...run('abc1234'), model: 'm.onnx@aaaaaaaaaaaa' })).toBe('모델 m.onnx@aaaaaaaaaaaa')
  expect(modelLabel(run('abc1234'))).toBeNull()
})
