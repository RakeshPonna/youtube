'use client'

import { useState, useEffect, useRef } from 'react'
import { fetchAPI, useWebSocket } from '@/lib/api'

interface LogEntry {
  timestamp: string
  level: string
  message: string
}

export default function LogsPage() {
  const [logs, setLogs] = useState<LogEntry[]>([])
  const [filter, setFilter] = useState<string>('ALL')
  const [autoScroll, setAutoScroll] = useState(true)
  const logsRef = useRef<HTMLDivElement>(null)
  const { lastMessage } = useWebSocket()

  const loadLogs = async () => {
    try {
      const data = await fetchAPI<{ logs: LogEntry[] }>('/api/logs')
      setLogs(data.logs || [])
    } catch {}
  }

  useEffect(() => { loadLogs() }, [])

  useEffect(() => {
    if (lastMessage?.type === 'log') {
      setLogs(prev => [...prev, lastMessage.data].slice(-500))
    } else if (lastMessage?.type === 'state_sync') {
      setLogs(lastMessage.data?.log || [])
    }
  }, [lastMessage])

  useEffect(() => {
    if (autoScroll && logsRef.current) {
      logsRef.current.scrollTop = logsRef.current.scrollHeight
    }
  }, [logs, autoScroll])

  const filtered = logs.filter(l => {
    if (filter === 'ALL') return true
    if (filter === 'ERROR') return l.level === 'ERROR'
    if (filter === 'WARNING') return l.level === 'WARNING'
    if (filter === 'SUCCESS') return l.message?.includes('✅')
    return true
  })

  const getLogClass = (entry: LogEntry) => {
    if (entry.level === 'ERROR') return 'log-error'
    if (entry.level === 'WARNING') return 'log-warning'
    if (entry.message?.includes('✅') || entry.message?.includes('complete')) return 'log-success'
    if (entry.message?.includes('🚀') || entry.message?.includes('Phase')) return 'log-info'
    return ''
  }

  return (
    <div className="fade-in" style={{ maxWidth: 1000, margin: '0 auto' }}>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 26, fontWeight: 700 }}>
            <span className="gradient-text">Automation Logs</span>
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
            Real-time pipeline activity stream
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {['ALL', 'SUCCESS', 'WARNING', 'ERROR'].map(f => (
            <button
              key={f}
              className={`btn ${filter === f ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => setFilter(f)}
              style={{ fontSize: 11, padding: '6px 12px' }}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
          {filtered.length} entries
        </span>
        <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer', fontSize: 12, color: 'var(--text-secondary)' }}>
          <input
            type="checkbox"
            checked={autoScroll}
            onChange={(e) => setAutoScroll(e.target.checked)}
            style={{ accentColor: 'var(--primary)' }}
          />
          Auto-scroll
        </label>
      </div>

      <div className="card" style={{ padding: 0 }}>
        {/* Terminal header */}
        <div style={{
          padding: '10px 16px',
          borderBottom: '1px solid var(--border)',
          display: 'flex', alignItems: 'center', gap: 8,
          background: 'var(--bg-elevated)',
        }}>
          <div style={{ display: 'flex', gap: 6 }}>
            {['#ff5f57', '#febc2e', '#28c840'].map(c => (
              <div key={c} style={{ width: 10, height: 10, borderRadius: '50%', background: c }} />
            ))}
          </div>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-muted)', marginLeft: 8 }}>
            automation.log — Zeal_into_myworld
          </span>
        </div>

        {/* Log stream */}
        <div
          ref={logsRef}
          style={{
            height: '65vh',
            overflowY: 'auto',
            padding: '12px 16px',
            background: 'rgba(0,0,0,0.4)',
          }}
        >
          {filtered.length === 0 && (
            <div style={{ textAlign: 'center', padding: '60px 20px', color: 'var(--text-muted)' }}>
              <div style={{ fontSize: 32, marginBottom: 12 }}>📋</div>
              <div>No log entries yet. Start the pipeline to see activity.</div>
            </div>
          )}
          {filtered.map((entry, i) => (
            <div key={i} className="log-entry">
              <span className="log-time">[{entry.timestamp}]</span>
              <span className={getLogClass(entry)} style={{ flex: 1 }}>
                {entry.message}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Refresh */}
      <div style={{ marginTop: 12, textAlign: 'right' }}>
        <button className="btn btn-ghost" onClick={loadLogs} style={{ fontSize: 11 }}>
          🔄 Refresh
        </button>
      </div>
    </div>
  )
}
