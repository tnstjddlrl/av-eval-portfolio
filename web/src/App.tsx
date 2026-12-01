import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { Layout } from './ui/Layout'

const router = createBrowserRouter([{ path: '/', element: <Layout />, children: [{ index: true, element: <p>준비 중</p> }] }])

export default function App() {
  return <RouterProvider router={router} />
}
