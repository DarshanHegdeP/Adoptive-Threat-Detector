import React from 'react'
import { NavLink, useLocation } from 'react-router-dom'

const NAV = [
  {
    section: 'Analysis',
    items: [
      { to: '/dashboard',  icon: '📊', label: 'Risk Dashboard' },
      { to: '/sessions',   icon: '🗂️', label: 'Session Timeline' },
      { to: '/anomaly',    icon: '📈', label: 'Anomaly Distribution' },
      { to: '/trust',      icon: '🔐', label: 'Trust Evolution' },
    ],
  },
  {
    section: 'Intelligence',
    items: [
      { to: '/peers',  icon: '👥', label: 'Peer Comparison' },
      { to: '/alerts', icon: '🚨', label: 'Alerts & Feedback' },
    ],
  },
]

export default function Sidebar({ selectedUser, setSelectedUser }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="sidebar-logo-icon">🛡️</div>
        <div>
          <div className="sidebar-logo-text">ThreatSight</div>
          <div className="sidebar-logo-sub">UEBA Platform</div>
        </div>
      </div>

      {NAV.map(group => (
        <div className="sidebar-section" key={group.section}>
          <div className="sidebar-section-label">{group.section}</div>
          {group.items.map(item => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `sidebar-nav-item${isActive ? ' active' : ''}`
              }
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </div>
      ))}

      {selectedUser && (
        <div className="sidebar-section" style={{ marginTop: 8 }}>
          <div className="sidebar-section-label">Focused User</div>
          <div className="card" style={{ padding: '10px 12px' }}>
            <div style={{ fontSize: 11, color: 'var(--accent-blue)', fontWeight: 600, marginBottom: 2 }}>
              {selectedUser}
            </div>
            <button
              className="btn btn-ghost"
              style={{ fontSize: 11, padding: '4px 8px', marginTop: 6 }}
              onClick={() => setSelectedUser(null)}
            >
              Clear selection
            </button>
          </div>
        </div>
      )}

      <div className="sidebar-footer">
        <div className="flex items-center gap-2" style={{ marginBottom: 8 }}>
          <span className="status-dot" />
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Backend connected</span>
        </div>
        <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>ThreatSight v1.0 — Fully adaptive ML</div>
      </div>
    </aside>
  )
}
