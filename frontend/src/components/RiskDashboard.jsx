import React, { useEffect, useState, useCallback } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, Legend,
} from 'recharts'
import { getUsers, getUserRisk, runPipeline } from '../api/api.js'

const riskColor = (v) => v >= 0.7 ? 'var(--risk-high)' : v >= 0.4 ? 'var(--risk-med)' : 'var(--risk-low)'
const actionBadge = (a) => {
  if (!a) return null
  const cls = a === 'restrict' ? 'badge-restrict' : a === 'warn' ? 'badge-warn' : 'badge-allow'
  return <span className={`badge ${cls}`}>{a.toUpperCase()}</span>
}

function UserCard({ u, selected, onClick }) {
  const risk = u.risk_probability ?? 0
  const trust = u.current_trust ?? u.trust_score ?? 0
  return (
    <div
      className="card"
      style={{
        cursor: 'pointer',
        border: selected
          ? '1px solid var(--accent-blue)'
          : '1px solid var(--border)',
        transition: 'all 0.2s',
      }}
      onClick={onClick}
    >
      <div className="flex items-center justify-between mb-2">
        <div style={{ fontWeight: 600, fontSize: 13 }}>{u.user_id}</div>
        {actionBadge(u.action)}
      </div>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 10 }}>
        {u.role || '—'} · {u.department || ''}
      </div>

      <div className="flex gap-4 mb-2" style={{ fontSize: 12 }}>
        <div>
          <div style={{ color: 'var(--text-muted)', fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 2 }}>Risk</div>
          <div style={{ color: riskColor(risk), fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
            {(risk * 100).toFixed(1)}%
          </div>
        </div>
        <div>
          <div style={{ color: 'var(--text-muted)', fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 2 }}>Trust</div>
          <div style={{ color: 'var(--accent-cyan)', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
            {(trust * 100).toFixed(1)}%
          </div>
        </div>
      </div>

      <div className="progress-bar">
        <div
          className="progress-bar-fill"
          style={{
            width: `${risk * 100}%`,
            background: `linear-gradient(90deg, ${riskColor(0)}, ${riskColor(risk)})`,
          }}
        />
      </div>
    </div>
  )
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="card" style={{ padding: '10px 14px', minWidth: 180 }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 6 }}>{label}</div>
      {payload.map((p) => (
        <div key={p.dataKey} className="flex justify-between gap-3" style={{ fontSize: 12, marginBottom: 3 }}>
          <span style={{ color: p.color }}>{p.name}</span>
          <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>
            {(p.value * 100).toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  )
}

export default function RiskDashboard({ selectedUser, setSelectedUser }) {
  const [users, setUsers] = useState([])
  const [riskSeries, setRiskSeries] = useState([])
  const [loading, setLoading] = useState(true)
  const [retraining, setRetraining] = useState(false)
  const [error, setError] = useState(null)

  const loadUsers = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await getUsers()
      setUsers(data)
      if (!selectedUser && data.length > 0) setSelectedUser(data[0].user_id)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { loadUsers() }, [loadUsers])

  useEffect(() => {
    if (!selectedUser) return
    getUserRisk(selectedUser).then(data => {
      const series = data.map(d => ({
        name: d.session_start ? d.session_start.slice(5, 16) : d.session_id?.slice(-6),
        risk: d.risk_probability,
        confidence: d.prediction_confidence,
        temporal: d.temporal_deviation_score,
      }))
      setRiskSeries(series)
    }).catch(() => {})
  }, [selectedUser])

  const handleRetrain = async () => {
    setRetraining(true)
    try { await runPipeline(); await loadUsers() }
    finally { setRetraining(false) }
  }

  const highRisk = users.filter(u => (u.risk_probability ?? 0) >= 0.7).length
  const warned   = users.filter(u => u.action === 'warn').length
  const restricted = users.filter(u => u.action === 'restrict').length
  const avgTrust   = users.length
    ? users.reduce((s, u) => s + (u.current_trust ?? u.trust_score ?? 0), 0) / users.length
    : 0

  if (loading) return <div className="loader-wrap"><div className="spinner" /><span>Running ML pipeline…</span></div>
  if (error) return <div className="error-box">⚠️ {error}</div>

  return (
    <div className="fade-in">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="page-title">Risk Dashboard</h1>
          <p className="page-subtitle">Real-time risk probability and policy actions — {users.length} users tracked</p>
        </div>
        <button className="btn btn-primary" onClick={handleRetrain} disabled={retraining}>
          {retraining ? '⚙️ Retraining…' : '🔄 Retrain Pipeline'}
        </button>
      </div>

      {/* KPI Row */}
      <div className="card-grid-3 mb-6">
        <div className="stat-tile">
          <div className="stat-label">High-Risk Users</div>
          <div className="stat-value risk-high">{highRisk}</div>
        </div>
        <div className="stat-tile">
          <div className="stat-label">Warned / Restricted</div>
          <div className="stat-value risk-medium">{warned} / <span className="risk-high">{restricted}</span></div>
        </div>
        <div className="stat-tile">
          <div className="stat-label">Avg Trust Score</div>
          <div className="stat-value" style={{ color: 'var(--accent-cyan)' }}>{(avgTrust * 100).toFixed(1)}%</div>
        </div>
      </div>

      {/* Risk chart */}
      <div className="card mb-6">
        <div className="flex items-center justify-between mb-3">
          <div className="card-title">Risk Probability Timeline — {selectedUser || 'Select a user'}</div>
          <span className="badge badge-blue">Live</span>
        </div>
        {riskSeries.length > 0 ? (
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={riskSeries} margin={{ top: 4, right: 8, bottom: 0, left: -8 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
              <YAxis domain={[0, 1]} tickFormatter={v => `${(v * 100).toFixed(0)}%`} />
              <Tooltip content={<CustomTooltip />} />
              <Legend />
              <ReferenceLine y={0.7} stroke="var(--risk-high)" strokeDasharray="4 2" label={{ value: 'High', fill: 'var(--risk-high)', fontSize: 10 }} />
              <ReferenceLine y={0.4} stroke="var(--risk-med)" strokeDasharray="4 2" label={{ value: 'Med', fill: 'var(--risk-med)', fontSize: 10 }} />
              <Line type="monotone" dataKey="risk" name="Risk Prob" stroke="var(--accent-red)" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="confidence" name="Confidence" stroke="var(--accent-blue)" strokeWidth={1.5} dot={false} strokeDasharray="4 2" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>Select a user to view risk timeline</div>
        )}
      </div>

      {/* User cards grid */}
      <div className="section-title">All Users</div>
      <div className="card-grid">
        {users.map(u => (
          <UserCard
            key={u.user_id}
            u={u}
            selected={u.user_id === selectedUser}
            onClick={() => setSelectedUser(u.user_id)}
          />
        ))}
      </div>
    </div>
  )
}
