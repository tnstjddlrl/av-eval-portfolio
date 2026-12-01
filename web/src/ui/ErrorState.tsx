import { type DataLoadError, type LoadErrorKind } from '../data/load'
import { t } from '../i18n'
import type { MessageKey } from '../i18n/ko'

const MESSAGE: Record<LoadErrorKind, MessageKey> = {
  not_found: 'error.notFound',
  corrupt: 'error.corrupt',
  network: 'error.network',
}

export function ErrorState({ error, onRetry }: { error: DataLoadError; onRetry: () => void }) {
  return (
    <div className="error-state" role="alert">
      <p>{t(MESSAGE[error.kind])}</p>
      <button type="button" onClick={onRetry}>
        {t('action.retry')}
      </button>
    </div>
  )
}
