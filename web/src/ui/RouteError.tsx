import { useRouteError } from 'react-router-dom'
import { t } from '../i18n'

/** 화면 코드 조각을 못 받거나(재배포 직후·끊긴 연결) 화면이 오류를 내도 메뉴는 남기고 한국어로 안내. */
export function RouteError() {
  const error = useRouteError()
  if (import.meta.env.DEV) console.error(error)
  return (
    <div className="error-state" role="alert">
      <p>{t('error.route')}</p>
      <button type="button" onClick={() => window.location.reload()}>
        {t('action.reload')}
      </button>
    </div>
  )
}
