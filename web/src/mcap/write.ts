// 메시지 목록을 공식 MCAP 라이브러리(@mcap/core)로 MCAP 파일 바이트로 쓴다.
// 압축은 하지 않는다: 브라우저에 압축기를 싣지 않기 위해서다(결정 기록 0009). MCAP 형식상 압축 없는 청크도 정상이다.
import { FrameTransform, Log, SceneUpdate } from '@foxglove/schemas/jsonschema'
import { McapWriter, TempBuffer } from '@mcap/core'
import { EGO_STATE_SCHEMA, type McapMessage, type McapMetadata, type SchemaName } from './scene'

const SCHEMAS: Record<SchemaName, object> = {
  'foxglove.SceneUpdate': SceneUpdate,
  'foxglove.FrameTransform': FrameTransform,
  'foxglove.Log': Log,
  'avp.EgoState': EGO_STATE_SCHEMA,
}

export async function writeMcap(
  messages: McapMessage[],
  { library = 'av-eval-portfolio', metadata = [] }: { library?: string; metadata?: McapMetadata[] } = {},
): Promise<Uint8Array> {
  const buffer = new TempBuffer()
  const writer = new McapWriter({ writable: buffer })
  await writer.start({ profile: '', library })
  const enc = new TextEncoder()
  const schemaIds = new Map<SchemaName, number>()
  const channels = new Map<string, { id: number; seq: number }>()
  for (const m of messages) {
    let ch = channels.get(m.topic)
    if (!ch) {
      let schemaId = schemaIds.get(m.schema)
      if (schemaId === undefined) {
        schemaId = await writer.registerSchema({ name: m.schema, encoding: 'jsonschema', data: enc.encode(JSON.stringify(SCHEMAS[m.schema])) })
        schemaIds.set(m.schema, schemaId)
      }
      ch = { id: await writer.registerChannel({ topic: m.topic, schemaId, messageEncoding: 'json', metadata: new Map() }), seq: 0 }
      channels.set(m.topic, ch)
    }
    await writer.addMessage({ channelId: ch.id, sequence: ch.seq++, logTime: m.logTime, publishTime: m.logTime, data: enc.encode(JSON.stringify(m.data)) })
  }
  for (const md of metadata) await writer.addMetadata({ name: md.name, metadata: new Map(Object.entries(md.entries)) })
  await writer.end()
  return buffer.get()
}
