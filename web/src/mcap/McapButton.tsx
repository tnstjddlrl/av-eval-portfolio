import { useId, useRef, useState } from 'react'
import { t } from '../i18n'

/** MCAP 받기 버튼: 만드는 중에는 다시 만들지 않고, 실패하면 알리고 다시 누를 수 있다. 실제 일은 onBuild가 한다.
 *
 * 만드는 중에도 disabled를 쓰지 않는다 — disabled가 되면 브라우저가 포커스를 body로 옮겨 키보드 사용자가 위치를 잃는다.
 * 대신 aria-disabled와 클릭 가드, 화면 낭독기용 상태 문구(role="status")를 쓴다.
 */
export function McapButton({ onBuild }: { onBuild: () => Promise<void> }) {
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const running = useRef(false)
  const hintId = useId()
  const click = async () => {
    if (running.current) return
    running.current = true
    setBusy(true)
    setFailed(false)
    try {
      await onBuild()
    } catch {
      setFailed(true)
    } finally {
      running.current = false
      setBusy(false)
    }
  }
  return (
    <>
      <button type="button" className="mcap-button" aria-disabled={busy} aria-describedby={hintId} onClick={click}
        title={t('scene.mcapTitle')}>
        {busy ? t('scene.mcapBusy') : t('scene.mcap')}
      </button>
      <span id={hintId} className="visually-hidden">{t('scene.mcapTitle')}</span>
      <span className="visually-hidden" role="status">{busy ? t('scene.mcapBusy') : ''}</span>
      {failed && (
        <span className="note mcap-error" role="alert">
          {t('scene.mcapError')}
        </span>
      )}
    </>
  )
}
