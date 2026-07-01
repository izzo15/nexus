import React, { useState, useEffect } from 'react'

const API = 'http://localhost:8000/v1/dashboard'

export default function ConsumerDashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 8000)  // refresh every 8 seconds
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const res = await fetch(`${API}/summary`)
      const json = await res.json()
      setData(json)
    } catch (e) {
      console.error('Dashboard fetch error', e)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <div className="loading-screen">Loading Nexus...</div>
  if (!data || !data.health) return <div className="loading-screen">Waiting for data...</div>

  const { health, score, scheduler, total_fixes, tasks_completed, ideas_generated, files_scanned, lines_of_code, feed } = data

  return (
    <div className="consumer-dashboard">
      {/* Header */}
      <header className="consumer-header">
        <div className="header-left">
          <h1>Nexus</h1>
          <p className="subtitle">Your self-improving AI assistant</p>
        </div>
        <div className="header-right">
          <div className="health-pill" style={{ backgroundColor: health.color }}>
            {health.label}
          </div>
          <span className="scheduler-badge">{scheduler === 'Running' ? '⚡ Live' : '⏸️ Paused'}</span>
        </div>
      </header>

      {/* Score & Stats */}
      <section className="score-section">
        <div className="score-circle" style={{ borderColor: health.color }}>
          <span className="score-number">{score}</span>
          <span className="score-label">Health Score</span>
        </div>
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-number">{total_fixes}</div>
            <div className="stat-label">Issues Fixed</div>
          </div>
          <div className="stat-card">
            <div className="stat-number">{tasks_completed}</div>
            <div className="stat-label">Tasks Done</div>
          </div>
          <div className="stat-card">
            <div className="stat-number">{ideas_generated}</div>
            <div className="stat-label">Ideas Generated</div>
          </div>
          <div className="stat-card">
            <div className="stat-number">{files_scanned}</div>
            <div className="stat-label">Files Monitored</div>
          </div>
        </div>
      </section>

      {/* Live Activity Feed */}
      <section className="activity-section">
        <h2>Recent Activity</h2>
        <div className="activity-feed">
          {feed.length === 0 ? (
            <p className="empty-feed">No recent activity. Nexus is waiting for tasks.</p>
          ) : (
            feed.map((event, i) => (
              <div key={i} className="feed-item">
                <span className="feed-icon">{event.icon}</span>
                <span className="feed-text">{event.text}</span>
                <span className="feed-time">{new Date(event.time).toLocaleTimeString()}</span>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Codebase Stats */}
      <footer className="consumer-footer">
        <span>{files_scanned} files</span>
        <span>·</span>
        <span>{lines_of_code?.toLocaleString()} lines of code</span>
        <span>·</span>
        <span>Auto-improving every hour</span>
      </footer>
    </div>
  )
}