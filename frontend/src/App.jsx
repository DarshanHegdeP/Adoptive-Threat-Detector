import React, { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import RiskDashboard from './components/RiskDashboard.jsx'
import SessionTimeline from './components/SessionTimeline.jsx'
import AnomalyDistribution from './components/AnomalyDistribution.jsx'
import TrustEvolution from './components/TrustEvolution.jsx'
import PeerComparison from './components/PeerComparison.jsx'
import AlertsFeedback from './components/AlertsFeedback.jsx'

export default function App() {
  const [selectedUser, setSelectedUser] = useState(null)

  return (
    <BrowserRouter>
      <div className="app-shell">
        <Sidebar selectedUser={selectedUser} setSelectedUser={setSelectedUser} />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<RiskDashboard selectedUser={selectedUser} setSelectedUser={setSelectedUser} />} />
            <Route path="/sessions" element={<SessionTimeline selectedUser={selectedUser} setSelectedUser={setSelectedUser} />} />
            <Route path="/anomaly" element={<AnomalyDistribution selectedUser={selectedUser} setSelectedUser={setSelectedUser} />} />
            <Route path="/trust" element={<TrustEvolution selectedUser={selectedUser} setSelectedUser={setSelectedUser} />} />
            <Route path="/peers" element={<PeerComparison selectedUser={selectedUser} setSelectedUser={setSelectedUser} />} />
            <Route path="/alerts" element={<AlertsFeedback />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
