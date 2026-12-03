// 이벤트 목록: 명령과 응답, 상태 변화, 충돌 위험, 연결 변화 — 최신이 위
import { t } from '../i18n'
import { eventTime } from './labels'
import type { EventView } from './state'

const TONE: Partial<Record<EventView['kind'], string>> = {
  accepted: 'ok',
  rejected: 'bad',
  lost: 'bad',
  not_sent: 'bad',
  error: 'bad',
  risk: 'warn',
  end: 'end',
  conn_lost: 'bad',
  resumed: 'ok',
}

export function EventList({ events, mode }: { events: EventView[]; mode: 'live' | 'recording' }) {
  return (
    <section className="live-events">
      <h2 id="live-events-title">{t('live.events')}</h2>
      {events.length === 0 && <p className="na">{t('live.noEvents')}</p>}
      <ol className="event-list" aria-labelledby="live-events-title" aria-live="polite">
        {events.map((e) => (
          <li key={e.id} className={TONE[e.kind] ?? ''}>
            <time>{eventTime(e.at, mode)}</time> {e.text}
          </li>
        ))}
      </ol>
    </section>
  )
}
