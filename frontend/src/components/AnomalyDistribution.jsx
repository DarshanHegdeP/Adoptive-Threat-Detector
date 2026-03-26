import React, { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, LineChart, Line, Legend,
} from 'recharts'
import { getAnomalyDistribution, getUserAnomaly, getUsers } from '../api/api.js'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="card" style={{ padding: '10px 14px' }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>Bin edge: {label}</div>
      {payload.map(p => (
        <div key={p.dataKey} style={{ fontSize: 12, color: p.color }}>
          {p.name}: {p.value}
        </div>
      ))}
    </div>
  )
}

export default function AnomalyDistribution({ selectedUser, setSelectedUser }) {
  const [dist, setDist] = useState(null)
  const [userSeries, setUserSeries] = useState([])
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    setLoading(true)
    Promise.all([getAnomalyDistribution(), getUsers()])
      .then(([d, u]) => {
        setDist(d)
        setUsers(u)
        if (!selectedUser && u.length) setSelectedUser(u[0].user_id)
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!selectedUser) return
    getUserAnomaly(selectedUser).then(d => {
      const series = d.map((row, i) => ({
        idx: i + 1,
        raw: row.raw_anomaly_score != null ? parseFloat(row.raw_anomaly_score.toFixed(4)) : null,
        percentile: row.relative_anomaly_percentile != null ? parseFloat(row.relative_anomaly_percentile.toFixed(1)) : null,
        label: row.anomaly_label,
      })).filter(r => r.raw != null)
      setUserSeries(series)
    }).catch(() => {})
  }, [selectedUser])

  const histData = dist && dist.bin_edges
    ? dist.histogram.map((count, i) => ({
        bin: dist.bin_edges[i]?.toFixed(3),
        count,
      }))
    : []

  if (loading) return <div className="loader-wrap"><div className="spinner" /><span>Loading anomaly data…</span></div>
  if (error) return <div className="error-box">⚠️ {error}</div>

  return (
    <div className="fade-in">
      <h1 className="page-title">Anomaly Distribution</h1>
      <p className="page-subtitle">Isolation Forest scores across all users + per-user timeline</p>

      {/* Global stats row */}
      {dist && (
        <div className="card-grid-3 mb-6">
          <div className="stat-tile">
            <div className="stat-label">Mean Score</div>
            <div className="stat-value" style={{ color: 'var(--accent-blue)', fontSize: 22 }}>
              {dist.mean?.toFixed(4)}
            </div>
          </div>
          <div className="stat-tile">
            <div className="stat-label">Std Dev</div>
            <div className="stat-value" style={{ color: 'var(--accent-purple)', fontSize: 22 }}>
              {dist.std?.toFixed(4)}
            </div>
          </div>
          <div className="stat-tile">
            <div className="stat-label">P95 Threshold</div>
            <div className="stat-value" style={{ color: 'var(--risk-high)', fontSize: 22 }}>
              {dist.p95?.toFixed(4)}
            </div>
          </div>
        </div>
      )}

      {/* Histogram */}
      <div className="card mb-6">
        <div className="card-title">All-User Anomaly Score Distribution</div>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={histData} margin={{ top: 4, right: 8, bottom: 0, left: -8 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="bin" tick={{ fontSize: 9 }} interval={4} />
            <YAxis />
            <Tooltip content={<CustomTooltip />} />
            <ReferenceLine
              x={dist?.p95?.toFixed(3)}
              stroke="var(--risk-high)"
              strokeDasharray="4 2"
              label={{ value: 'P95', position: 'top', fill: 'var(--risk-high)', fontSize: 10 }}
            />
            <Bar dataKey="count" name="Sessions" fill="var(--accent-blue)" radius={[2, 2, 0, 0]} opacity={0.8} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* User picker + per-user line chart */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <div className="card-title">Per-User Anomaly Score Timeline</div>
          <select value={selectedUser || ''} onChange={e => setSelectedUser(e.target.value)} style={{ width: 160 }}>
            {users.map(u => <option key={u.user_id} value={u.user_id}>{u.user_id}</option>)}
          </select>
        </div>
        {userSeries.length > 0 ? (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={userSeries} margin={{ top: 4, right: 8, bottom: 0, left: -8 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="idx" tick={{ fontSize: 10 }} />
              <YAxis yAxisId="left" tickFormatter={v => v.toFixed(2)} />
              <YAxis yAxisId="right" orientation="right" domain={[0, 100]} tickFormatter={v => `${v}%`} />
              <Tooltip formatter={(v, n) => [v, n]} />
              <Legend />
              <Line yAxisId="left" type="monotone" dataKey="raw" name="Raw Score" stroke="var(--accent-purple)" strokeWidth={2} dot={false} />
              <Line yAxisId="right" type="monotone" dataKey="percentile" name="Percentile %" stroke="var(--accent-orange)" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>No data for selected user</div>
        )}
      </div>
    </div>
  )
}
