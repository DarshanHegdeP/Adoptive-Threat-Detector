import React, { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend, ReferenceLine, Area, AreaChart,
} from 'recharts'
import { getUserTrust, getUsers } from '../api/api.js'

const trendColor = t => t > 0 ? 'var(--risk-low)' : t < 0 ? 'var(--risk-high)' : 'var(--text-muted)'
const trendLabel = t => t > 0.002 ? '↑ Rising' : t < -0.002 ? '↓ Falling' : '→ Stable'

export default function TrustEvolution({ selectedUser, setSelectedUser }) {
  const [users, setUsers] = useState([])
  const [series, setSeries] = useState([])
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
    getUserTrust(selectedUser).then(d => {
      setSeries(d.map((r, i) => ({
        idx: i + 1,
        trust: r.trust_score != null ? parseFloat((r.trust_score * 100).toFixed(2)) : null,
        risk: r.risk_probability != null ? parseFloat((r.risk_probability * 100).toFixed(2)) : null,
        trend: r.trust_trend,
      })).filter(r => r.trust != null))
    }).catch(() => {})
  }, [selectedUser])

  const lastPoint = series[series.length - 1]
  const firstTrust = series[0]?.trust ?? 50
  const lastTrust = lastPoint?.trust ?? 50
  const delta = lastTrust - firstTrust

  if (loading) return <div className="loader-wrap"><div className="spinner" /><span>Loading trust data…</span></div>
  if (error) return <div className="error-box">⚠️ {error}</div>

  return (
    <div className="fade-in">
      <h1 className="page-title">Trust Evolution</h1>
      <p className="page-subtitle">EMA-based trust score evolution over sessions — higher trust = lower risk observed</p>

      {/* User picker */}
      <div className="flex items-center gap-3 mb-6">
        <label style={{ fontSize: 12, color: 'var(--text-muted)' }}>User:</label>
        <select value={selectedUser || ''} onChange={e => setSelectedUser(e.target.value)} style={{ width: 180 }}>
          {users.map(u => <option key={u.user_id} value={u.user_id}>{u.user_id}</option>)}
        </select>
      </div>

      {/* KPIs */}
      {lastPoint && (
        <div className="card-grid-3 mb-6">
          <div className="stat-tile">
            <div className="stat-label">Current Trust</div>
            <div className="stat-value" style={{ color: 'var(--accent-cyan)' }}>
              {lastTrust.toFixed(1)}%
            </div>
          </div>
          <div className="stat-tile">
            <div className="stat-label">Change (start → now)</div>
            <div className="stat-value" style={{ color: delta >= 0 ? 'var(--risk-low)' : 'var(--risk-high)', fontSize: 22 }}>
              {delta >= 0 ? '+' : ''}{delta.toFixed(1)}%
            </div>
          </div>
          <div className="stat-tile">
            <div className="stat-label">Trend Direction</div>
            <div className="stat-value" style={{ color: trendColor(lastPoint.trend ?? 0), fontSize: 20 }}>
              {trendLabel(lastPoint.trend ?? 0)}
            </div>
          </div>
        </div>
      )}

      {/* Chart */}
      <div className="card mb-6">
        <div className="card-title">Trust Score vs Risk Probability (%) — {selectedUser}</div>
        {series.length > 0 ? (
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={series} margin={{ top: 4, right: 8, bottom: 0, left: -8 }}>
              <defs>
                <linearGradient id="trustGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#4fd1c5" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#4fd1c5" stopOpacity={0.02} />
                </linearGradient>
                <linearGradient id="riskGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#fc8181" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#fc8181" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="idx" tick={{ fontSize: 10 }} />
              <YAxis domain={[0, 100]} tickFormatter={v => `${v}%`} />
              <Tooltip formatter={(v, n) => [`${v.toFixed(1)}%`, n]} />
              <Legend />
              <ReferenceLine y={50} stroke="rgba(255,255,255,0.1)" strokeDasharray="4 2" />
              <Area type="monotone" dataKey="trust" name="Trust Score" stroke="var(--accent-cyan)" fill="url(#trustGrad)" strokeWidth={2} dot={false} />
              <Area type="monotone" dataKey="risk" name="Risk %" stroke="var(--risk-high)" fill="url(#riskGrad)" strokeWidth={1.5} dot={false} strokeDasharray="4 3" />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>No data available</div>
        )}
      </div>

      {/* Users table */}
      <div className="card">
        <div className="card-title mb-3">All Users Trust Summary</div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>User</th>
                <th>Role</th>
                <th>Trust Score</th>
                <th>Trend</th>
                <th>Risk Prob</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => {
                const trust = u.current_trust ?? u.trust_score ?? 0
                const risk = u.risk_probability ?? 0
                const isSelected = u.user_id === selectedUser
                return (
                  <tr
                    key={u.user_id}
                    style={{ cursor: 'pointer', background: isSelected ? 'rgba(99,179,237,0.07)' : '' }}
                    onClick={() => setSelectedUser(u.user_id)}
                  >
                    <td>{u.user_id}</td>
                    <td><span className="badge badge-purple">{u.role || '—'}</span></td>
                    <td style={{ color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                      {(trust * 100).toFixed(1)}%
                      <div className="progress-bar mt-1" style={{ width: 80 }}>
                        <div className="progress-bar-fill" style={{ width: `${trust * 100}%`, background: 'var(--accent-cyan)' }} />
                      </div>
                    </td>
                    <td style={{ color: trendColor(u.trust_trend ?? 0) }}>{trendLabel(u.trust_trend ?? 0)}</td>
                    <td style={{ color: risk >= 0.7 ? 'var(--risk-high)' : risk >= 0.4 ? 'var(--risk-med)' : 'var(--risk-low)', fontFamily: 'var(--font-mono)' }}>
                      {(risk * 100).toFixed(1)}%
                    </td>
                    <td>
                      <span className={`badge ${u.action === 'restrict' ? 'badge-restrict' : u.action === 'warn' ? 'badge-warn' : 'badge-allow'}`}>
                        {u.action || '—'}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
