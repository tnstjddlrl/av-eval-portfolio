// 장면 화면의 "MCAP 받기"가 버튼을 누를 때만 불러오는 모듈(첫 화면 용량에 넣지 않으려고 동적 import).
import type { EpisodeJson, MapJson } from '../data/types'
import { episodeMessages, episodeMetadata } from './scene'
import { writeMcap } from './write'

export const mcapFileName = (sceneId: string, driver: string) => `${sceneId}-${driver}.mcap`

export async function downloadEpisodeMcap(
  ep: EpisodeJson,
  map: MapJson,
  info: { sceneId: string; driver: string; driverLabel: string; outcomeText: string },
): Promise<void> {
  const bytes = await writeMcap(episodeMessages(ep, map, info), { metadata: episodeMetadata(ep) })
  const url = URL.createObjectURL(new Blob([bytes as BlobPart], { type: 'application/octet-stream' }))
  try {
    const a = document.createElement('a')
    a.href = url
    a.download = mcapFileName(info.sceneId, info.driver)
    document.body.appendChild(a)
    a.click()
    a.remove()
  } finally {
    setTimeout(() => URL.revokeObjectURL(url), 10_000) // 내려받기가 시작된 뒤 해제
  }
}
