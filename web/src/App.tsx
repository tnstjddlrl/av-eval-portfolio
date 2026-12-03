import { lazy, Suspense } from 'react'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { t } from './i18n'
import { Layout } from './ui/Layout'
import { RouteError } from './ui/RouteError'
import { Loading } from './ui/Loading'
import Home from './pages/Home'

const Scorecard = lazy(() => import('./pages/Scorecard'))
const Scenes = lazy(() => import('./pages/Scenes'))
const SceneView = lazy(() => import('./pages/SceneView'))
const About = lazy(() => import('./pages/About'))
const Failures = lazy(() => import('./pages/Failures'))
const Runs = lazy(() => import('./pages/Runs'))
const Live = lazy(() => import('./pages/Live'))

const page = (el: React.ReactNode) => <Suspense fallback={<Loading />}>{el}</Suspense>

const router = createBrowserRouter([
  {
    path: '/',
    element: <Layout />,
    errorElement: <RouteError />,
    children: [
      {
        errorElement: <RouteError />,
        children: [
      { index: true, element: <Home /> },
      { path: 'scorecard', element: page(<Scorecard />) },
      { path: 'scenes', element: page(<Scenes />) },
      { path: 'scenes/:sceneId', element: page(<SceneView />) },
      { path: 'failures', element: page(<Failures />) },
      { path: 'about', element: page(<About />) },
      { path: 'runs', element: page(<Runs />) },
      { path: 'live', element: page(<Live />) },
      { path: '*', element: <p className="error-state">{t('notFound')}</p> },
        ],
      },
    ],
  },
])

export default function App() {
  return <RouterProvider router={router} />
}
