import { NavLink, Outlet } from 'react-router-dom'
import { t } from '../i18n'

export function Layout() {
  return (
    <div className="layout">
      <header className="site-header">
        <span className="site-title">{t('site.title')}</span>
        <nav aria-label="주 메뉴">
          <NavLink to="/" end>{t('nav.home')}</NavLink>
          <NavLink to="/scorecard">{t('nav.scorecard')}</NavLink>
          <NavLink to="/scenes">{t('nav.scenes')}</NavLink>
          <NavLink to="/failures">{t('nav.failures')}</NavLink>
          <NavLink to="/live">{t('nav.live')}</NavLink>
          <NavLink to="/about">{t('nav.about')}</NavLink>
        </nav>
      </header>
      <main className="site-main">
        <Outlet />
      </main>
    </div>
  )
}
