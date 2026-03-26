import React, { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell,
} from 'recharts'
import { getUsers, getUserSessions } from '../api/api.js'

const riskColor = v => v >= 0.7 ? 'var(--risk-high)' : v >= 0.4 ? 'var(--risk-med)' : 'var(--risk-low)'
const actionBadge = a => {
  if (!a) return null
  const cls = a === 'restrict' ? 'badge-restrict' : a === 'warn' ? 'badge-warn' : 'badge-allow'
  return <span className={`badge ${cls}`}>{a.toUpperCase()}</span>
}

const fmt = dt => dt ? dt.slice(5, 16).replace('T', ' ') : '—'

export default function SessionTimeline({ selectedUser, setSelectedUser }) {
  const [users, setUsers] = useState([])
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    getUsers().then(d => { setUsers(d); if (!selectedUser && d.length) setSelectedUser(d[0].user_id) })
      .catch(e => setError(e.message))
  }, [])

  useEffect(() => {
    if (!selectedUser) return
    setLoading(true)
    getUserSessions(selectedUser, 50)
      .then(d => setSessions([...d].reverse()))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [selectedUser])

  const chartData = sessions.map((s, i) => ({
    idx: i + 1,
    risk: +(s.risk_probability * 100).toFixed(1),
    anomaly: +(s.relative_anomaly_percentile ?? 0).toFixed(1),
  }))

  return (
    <div className="fade-in">
      <h1 className="page-title">Session Timeline</h1>
      <p className="page-subtitle">Per-session feature breakdown with risk and anomaly scores</p>

      {/* User picker */}
      <div className="flex items-center gap-3 mb-6">
        <label style={{ fontSize: 12, color: 'var(--text-muted)' }}>User:</label>
        <select value={selectedUser || ''} onChange={e => setSelectedUser(e.target.value)}>
          {users.map(u => <option key={u.user_id} value={u.user_id}>{u.user_id}</option>)}
        </select>
        <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{sessions.length} sessions loaded</span>
      </div>

      {/* Sparkline chart */}
      {sessions.length > 0 && (
        <div className="card mb-6">
          <div className="card-title">Risk % vs Anomaly Percentile per Session</div>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: -14 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="idx" tick={{ fontSize: 10 }} />
              <YAxis domain={[0, 100]} tickFormatter={v => `${v}%`} />
              <Tooltip formatter={(v, n) => [`${v}%`, n]} />
              <Bar dataKey="risk" name="Risk %" radius={[3, 3, 0, 0]}>
                {chartData.map((d, i) => (
                  <Cell key={i} fill={riskColor(d.risk / 100)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Table */}
      {loading ? (
        <div className="loader-wrap"><div className="spinner" /><span>Loading sessions…</span></div>
      ) : error ? (
        <div className="error-box">⚠️ {error}</div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Session Start</th>
                  <th>Hour</th>
                  <th>Duration (min)</th>
                  <th>Files</th>
                  <th>Downloads (MB)</th>
                  <th>Commands/hr</th>
                  <th>Off-hours P</th>
                  <th>Anomaly %ile</th>
                  <th>Risk Prob</th>
                  <th>Trust</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s, i) => (
                  <tr key={s.session_id}>
                    <td style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', fontSize: 11 }}>{i + 1}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 11 }}>{fmt(s.session_start)}</td>
                    <td>{s.login_hour ?? '—'}</td>
                    <td>{s.session_duration_min != null ? s.session_duration_min.toFixed(1) : '—'}</td>
                    <td>{s.files_accessed_count ?? '—'}</td>
                    <td>{s.download_volume_mb != null ? s.download_volume_mb.toFixed(2) : '—'}</td>
                    <td>{s.command_frequency != null ? s.command_frequency.toFixed(2) : '—'}</td>
                    <td style={{ color: (s.off_hours_probability ?? 0) > 0.5 ? 'var(--risk-med)' : 'var(--text-secondary)' }}>
                      {s.off_hours_probability != null ? s.off_hours_probability.toFixed(2) : '—'}
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', color: riskColor((s.relative_anomaly_percentile ?? 0) / 100) }}>
                      {s.relative_anomaly_percentile != null ? s.relative_anomaly_percentile.toFixed(1) : '—'}
                    </td>
                    <td>
                      <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: riskColor(s.risk_probability ?? 0) }}>
                        {s.risk_probability != null ? (s.risk_probability * 100).toFixed(1) + '%' : '—'}
                      </span>
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>
                      {s.trust_score != null ? (s.trust_score * 100).toFixed(1) + '%' : '—'}
                    </td>
                    <td>{actionBadge(s.action)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
