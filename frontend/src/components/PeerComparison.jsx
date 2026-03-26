import React, { useEffect, useState } from 'react'
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, Tooltip, Legend,
} from 'recharts'
import { getUserPeer, getUsers } from '../api/api.js'

const FEATURE_LABELS = {
  files_accessed_count: 'Files Accessed',
  download_volume_mb: 'Download Vol.',
  command_frequency: 'Command Freq.',
  privilege_usage_rate: 'Privilege Rate',
  sensitive_access_ratio: 'Sensitive Access',
  off_hours_probability: 'Off-Hours Prob.',
  session_duration_min: 'Session Duration',
}

const label = k => FEATURE_LABELS[k] || k.replace(/_/g, ' ')

// Normalize values for radar chart using peer_mean + peer_std
function normalize(val, mean, std) {
  if (!std) return 0.5
  const z = (val - mean) / std
  return Math.min(Math.max((z + 3) / 6, 0), 1) // z in [-3,3] → [0,1]
}

export default function PeerComparison({ selectedUser, setSelectedUser }) {
  const [users, setUsers] = useState([])
  const [peerData, setPeerData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    getUsers().then(d => {
      setUsers(d)
      if (!selectedUser && d.length) setSelectedUser(d[0].user_id)
      setLoading(false)
    }).catch(e => { setError(e.message); setLoading(false) })
  }, [])

  useEffect(() => {
    if (!selectedUser) return
    getUserPeer(selectedUser).then(d => setPeerData(d)).catch(e => setError(e.message))
  }, [selectedUser])

  const radarData = peerData?.comparisons?.map(c => ({
    feature: label(c.feature),
    User: parseFloat((normalize(c.user_value, c.peer_mean, c.peer_std) * 100).toFixed(1)),
    'Peer Avg': 50,
  })) || []

  return (
    <div className="fade-in">
      <h1 className="page-title">Peer Comparison</h1>
      <p className="page-subtitle">Compare behavioral features against peer group (same role) — normalized Z-scores</p>

      {/* User picker */}
      <div className="flex items-center gap-3 mb-6">
        <label style={{ fontSize: 12, color: 'var(--text-muted)' }}>User:</label>
        <select value={selectedUser || ''} onChange={e => setSelectedUser(e.target.value)} style={{ width: 180 }}>
          {users.map(u => <option key={u.user_id} value={u.user_id}>{u.user_id}</option>)}
        </select>
        {peerData && (
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            Role: <strong style={{ color: 'var(--accent-purple)' }}>{peerData.role}</strong>
            {' · '}Peer group: <strong style={{ color: 'var(--accent-blue)' }}>{peerData.peer_count}</strong> users
          </span>
        )}
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : error ? (
        <div className="error-box">⚠️ {error}</div>
      ) : peerData ? (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
          {/* Radar chart */}
          <div className="card">
            <div className="card-title">Behavioral Profile Radar</div>
            <p style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 12 }}>
              Values normalized: 50% = peer average, &gt;50% = above peers
            </p>
            <ResponsiveContainer width="100%" height={320}>
              <RadarChart data={radarData} margin={{ top: 10, right: 30, bottom: 10, left: 30 }}>
                <PolarGrid stroke="rgba(255,255,255,0.08)" />
                <PolarAngleAxis
                  dataKey="feature"
                  tick={{ fill: 'var(--text-secondary)', fontSize: 10 }}
                />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: 'var(--text-muted)', fontSize: 9 }} />
                <Radar name={selectedUser} dataKey="User" stroke="var(--accent-blue)" fill="var(--accent-blue)" fillOpacity={0.2} strokeWidth={2} />
                <Radar name="Peer Average" dataKey="Peer Avg" stroke="var(--accent-purple)" fill="var(--accent-purple)" fillOpacity={0.1} strokeWidth={1.5} strokeDasharray="4 2" />
                <Legend />
                <Tooltip formatter={(v, n) => [`${v}%`, n]} />
              </RadarChart>
            </ResponsiveContainer>
          </div>

          {/* Raw comparison table */}
          <div className="card">
            <div className="card-title">Feature Detail</div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Feature</th>
                    <th>User Value</th>
                    <th>Peer Mean</th>
                    <th>Peer Std</th>
                    <th>Deviation</th>
                  </tr>
                </thead>
                <tbody>
                  {peerData.comparisons.map(c => {
                    const z = c.peer_std > 0.001 ? (c.user_value - c.peer_mean) / c.peer_std : 0
                    const devColor = Math.abs(z) > 2 ? 'var(--risk-high)' : Math.abs(z) > 1 ? 'var(--risk-med)' : 'var(--risk-low)'
                    return (
                      <tr key={c.feature}>
                        <td style={{ fontSize: 11 }}>{label(c.feature)}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>{c.user_value.toFixed(3)}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: 'var(--text-muted)' }}>{c.peer_mean.toFixed(3)}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: 'var(--text-muted)' }}>{c.peer_std.toFixed(3)}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', color: devColor, fontSize: 12, fontWeight: 600 }}>
                          {z >= 0 ? '+' : ''}{z.toFixed(2)}σ
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>Select a user to view peer comparison</div>
      )}
    </div>
  )
}
