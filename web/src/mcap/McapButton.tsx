import { useState } from 'react'
import { t } from '../i18n'

/** MCAP 받기 버튼: 만드는 중에는 누를 수 없고, 실패하면 알리고 다시 누를 수 있다. 실제 일은 onBuild가 한다. */
export function McapButton({ onBuild }: { onBuild: () => Promise<void> }) {
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const click = async () => {
    setBusy(true)
    setFailed(false)
    try {
      await onBuild()
    } catch {
      setFailed(true)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <button type="button" className="mcap-button" disabled={busy} onClick={click} title={t('scene.mcapTitle')}>
        {busy ? t('scene.mcapBusy') : t('scene.mcap')}
      </button>
      {failed && (
        <span className="note mcap-error" role="alert">
          {t('scene.mcapError')}
        </span>
      )}
    </>
  )
}
