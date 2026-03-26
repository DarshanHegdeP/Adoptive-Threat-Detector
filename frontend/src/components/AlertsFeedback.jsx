import React, { useEffect, useState } from 'react'
import { getAlerts, getEvaluation, submitFeedback, getFeedback } from '../api/api.js'

const riskColor = v => v >= 0.7 ? 'var(--risk-high)' : v >= 0.4 ? 'var(--risk-med)' : 'var(--risk-low)'

const ANALYST_LABELS = ['true_positive', 'false_positive', 'needs_review']

function MetricBadge({ label, value, color }) {
  return (
    <div className="stat-tile" style={{ textAlign: 'center' }}>
      <div className="stat-label">{label}</div>
      <div className="stat-value" style={{ color: color || 'var(--text-primary)', fontSize: 22 }}>
        {value ?? '—'}
      </div>
    </div>
  )
}

export default function AlertsFeedback() {
  const [alerts, setAlerts] = useState([])
  const [evaluation, setEvaluation] = useState(null)
  const [feedbackList, setFeedbackList] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [selectedSession, setSelectedSession] = useState(null)
  const [form, setForm] = useState({ analyst_label: 'true_positive', notes: '' })
  const [successMsg, setSuccessMsg] = useState('')
  const [error, setError] = useState(null)

  useEffect(() => {
    setLoading(true)
    Promise.all([getAlerts(100), getEvaluation(), getFeedback()])
      .then(([a, e, f]) => { setAlerts(a); setEvaluation(e); setFeedbackList(f) })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!selectedSession) return
    setSubmitting(true)
    try {
      await submitFeedback({
        session_id: selectedSession.session_id,
        user_id: selectedSession.user_id,
        analyst_label: form.analyst_label,
        notes: form.notes,
      })
      setSuccessMsg(`✅ Feedback submitted for ${selectedSession.session_id.slice(-8)}`)
      setSelectedSession(null)
      setForm({ analyst_label: 'true_positive', notes: '' })
      getFeedback().then(setFeedbackList)
      setTimeout(() => setSuccessMsg(''), 3000)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const rm = evaluation?.risk_model || {}
  const ad = evaluation?.anomaly_detection || {}
  const fi = evaluation?.feature_importances || {}

  const topFeatures = Object.entries(fi)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 8)

  if (loading) return <div className="loader-wrap"><div className="spinner" /><span>Loading alerts…</span></div>
  if (error) return <div className="error-box">⚠️ {error}</div>

  return (
    <div className="fade-in">
      <h1 className="page-title">Alerts & Feedback</h1>
      <p className="page-subtitle">High-risk sessions · Model evaluation · Analyst review loop</p>

      {/* evaluation KPIs */}
      {evaluation && (
        <div style={{ marginBottom: 24 }}>
          <div className="section-title">Model Evaluation Metrics</div>
          <div className="card-grid-3" style={{ gridTemplateColumns: 'repeat(6, 1fr)' }}>
            <MetricBadge label="ROC-AUC" value={rm.roc_auc?.toFixed(3)} color="var(--accent-green)" />
            <MetricBadge label="Precision" value={rm.precision?.toFixed(3)} color="var(--accent-blue)" />
            <MetricBadge label="Recall" value={rm.recall?.toFixed(3)} color="var(--accent-cyan)" />
            <MetricBadge label="F1 Score" value={rm.f1?.toFixed(3)} color="var(--accent-purple)" />
            <MetricBadge label="IF Contamination" value={ad.contamination_used?.toFixed(3)} color="var(--accent-orange)" />
            <MetricBadge label="High-Risk Labels" value={evaluation.label_distribution?.high_risk_count} color="var(--risk-high)" />
          </div>
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: 20, marginBottom: 24 }}>
        {/* Feature importances */}
        {topFeatures.length > 0 && (
          <div className="card">
            <div className="card-title">Top Feature Importances (Risk Model)</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 8 }}>
              {topFeatures.map(([feat, val]) => (
                <div key={feat}>
                  <div className="flex justify-between mb-1">
                    <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{feat.replace(/_/g, ' ')}</span>
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: 'var(--accent-blue)' }}>{(val * 100).toFixed(1)}%</span>
                  </div>
                  <div className="progress-bar">
                    <div className="progress-bar-fill" style={{ width: `${val * 100}%`, background: 'linear-gradient(90deg, var(--accent-blue), var(--accent-purple))' }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Policy distribution */}
        {evaluation?.policy_summary && (
          <div className="card">
            <div className="card-title">Policy Distribution</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
              {Object.entries(evaluation.policy_summary).map(([action, count]) => (
                <div key={action}>
                  <div className="flex justify-between mb-1">
                    <span className={`badge ${action === 'restrict' ? 'badge-restrict' : action === 'warn' ? 'badge-warn' : 'badge-allow'}`}>
                      {action.toUpperCase()}
                    </span>
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: 14, fontWeight: 700 }}>{count}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Feedback form */}
      {selectedSession && (
        <div className="card mb-6" style={{ borderColor: 'var(--accent-purple)', boxShadow: 'var(--shadow-glow-purple)' }}>
          <div className="section-title" style={{ color: 'var(--accent-purple)' }}>Submit Analyst Feedback</div>
          <div className="flex gap-3 mb-3" style={{ flexWrap: 'wrap' }}>
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>Session</div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>{selectedSession.session_id.slice(-14)}</div>
            </div>
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>User</div>
              <div style={{ fontSize: 12, color: 'var(--accent-blue)' }}>{selectedSession.user_id}</div>
            </div>
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>Risk</div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: riskColor(selectedSession.risk_probability) }}>
                {(selectedSession.risk_probability * 100).toFixed(1)}%
              </div>
            </div>
          </div>
          <form onSubmit={handleSubmit}>
            <div className="flex gap-3 mb-3" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
              <div>
                <label style={{ fontSize: 11, color: 'var(--text-muted)', display: 'block', marginBottom: 4 }}>Classification</label>
                <select value={form.analyst_label} onChange={e => setForm(f => ({ ...f, analyst_label: e.target.value }))}>
                  {ANALYST_LABELS.map(l => <option key={l}>{l}</option>)}
                </select>
              </div>
              <div style={{ flex: 1, minWidth: 200 }}>
                <label style={{ fontSize: 11, color: 'var(--text-muted)', display: 'block', marginBottom: 4 }}>Notes (optional)</label>
                <input
                  type="text"
                  value={form.notes}
                  onChange={e => setForm(f => ({ ...f, notes: e.target.value }))}
                  placeholder="Analyst notes…"
                  style={{ width: '100%' }}
                />
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? 'Submitting…' : '✓ Submit'}
              </button>
              <button type="button" className="btn btn-ghost" onClick={() => setSelectedSession(null)}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {successMsg && (
        <div style={{ background: 'rgba(104,211,145,0.1)', border: '1px solid rgba(104,211,145,0.3)', borderRadius: 6, padding: '10px 16px', color: 'var(--risk-low)', marginBottom: 16, fontSize: 13 }}>
          {successMsg}
        </div>
      )}

      {/* Alerts table */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <div className="card-title">High-Risk Sessions ({alerts.length})</div>
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Click a row to submit feedback</span>
        </div>
        {alerts.length === 0 ? (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>No high-risk alerts found</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Session ID</th>
                  <th>User</th>
                  <th>Role</th>
                  <th>Time</th>
                  <th>Risk Prob</th>
                  <th>Confidence</th>
                  <th>Trust</th>
                  <th>Drift</th>
                  <th>Action</th>
                  <th>Feedback</th>
                </tr>
              </thead>
              <tbody>
                {alerts.map((a) => {
                  const hasFeedback = feedbackList.some(f => f.session_id === a.session_id)
                  const isSelected = selectedSession?.session_id === a.session_id
                  return (
                    <tr
                      key={a.session_id}
                      style={{ cursor: 'pointer', background: isSelected ? 'rgba(159,122,234,0.08)' : '' }}
                      onClick={() => setSelectedSession(a)}
                    >
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: 11 }}>{a.session_id?.slice(-12)}</td>
                      <td style={{ color: 'var(--accent-blue)' }}>{a.user_id}</td>
                      <td>{a.role}</td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: 11 }}>
                        {a.session_start ? a.session_start.slice(5, 16).replace('T', ' ') : '—'}
                      </td>
                      <td>
                        <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: riskColor(a.risk_probability ?? 0) }}>
                          {a.risk_probability != null ? (a.risk_probability * 100).toFixed(1) + '%' : '—'}
                        </span>
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)', fontSize: 12 }}>
                        {a.prediction_confidence != null ? (a.prediction_confidence * 100).toFixed(0) + '%' : '—'}
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)', fontSize: 12 }}>
                        {a.trust_score != null ? (a.trust_score * 100).toFixed(1) + '%' : '—'}
                      </td>
                      <td>
                        {a.temporal_drift_flag ? (
                          <span className="badge badge-warn">DRIFT</span>
                        ) : (
                          <span style={{ color: 'var(--text-muted)', fontSize: 11 }}>—</span>
                        )}
                      </td>
                      <td>
                        <span className={`badge ${a.action === 'restrict' ? 'badge-restrict' : 'badge-warn'}`}>
                          {a.action?.toUpperCase()}
                        </span>
                      </td>
                      <td>
                        {hasFeedback ? (
                          <span className="badge badge-allow">✓ Reviewed</span>
                        ) : (
                          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Pending</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Submitted feedback log */}
      {feedbackList.length > 0 && (
        <div className="card mt-4">
          <div className="card-title">Submitted Feedback Log ({feedbackList.length})</div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Session</th>
                  <th>User</th>
                  <th>Classification</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {feedbackList.map((f, i) => (
                  <tr key={i}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 11 }}>{f.session_id?.slice(-12)}</td>
                    <td style={{ color: 'var(--accent-blue)' }}>{f.user_id}</td>
                    <td>
                      <span className={`badge ${f.analyst_label === 'true_positive' ? 'badge-restrict' : f.analyst_label === 'false_positive' ? 'badge-allow' : 'badge-warn'}`}>
                        {f.analyst_label}
                      </span>
                    </td>
                    <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{f.notes || '—'}</td>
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
