import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import EventDetail from './pages/EventDetail'
import ContractFeed from './pages/ContractFeed'
import MobilizationPage from './pages/MobilizationPage'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/events/:id" element={<EventDetail />} />
        <Route path="/contracts" element={<ContractFeed />} />
        <Route path="/mobilization" element={<MobilizationPage />} />
      </Routes>
    </Layout>
  )
}
