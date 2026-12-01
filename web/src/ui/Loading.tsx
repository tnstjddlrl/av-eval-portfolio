import { t } from '../i18n'

export function Loading() {
  return (
    <div className="loading" aria-busy="true">
      {t('state.loading')}
    </div>
  )
}
