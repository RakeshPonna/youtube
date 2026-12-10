'use client'

import { useState, useEffect, useCallback } from 'react'
import { fetchAPI, postAPI, useWebSocket } from '@/lib/api'

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface PhaseStatus {
  [key: string]: string
}

interface PipelineState {
  status: string
  current_phase: string | null
  progress: number
  today_date: string | null
  phases: PhaseStatus
  videos: any[]
  log: any[]
}

const PHASES = [
  { key: 'research', label: 'AI Research', icon: '🔍', time: '7:00 AM' },
  { key: 'scripting', label: 'Scripts', icon: '📝', time: '7:30 AM' },
  { key: 'voiceover', label: 'Voiceover', icon: '🎙️', time: '7:45 AM' },
  { key: 'visuals', label: 'Visuals', icon: '🎨', time: '8:00 AM' },
  { key: 'thumbnails', label: 'Thumbnails', icon: '🖼️', time: '8:10 AM' },
  { key: 'editing', label: 'Rendering', icon: '🎬', time: '8:20 AM' },
  { key: 'publishing', label: 'Publish', icon: '📤', time: '9:00 AM' },
]

function StatusPill({ status }: { status: string }) {
  return (
    <span className={`status-pill ${status}`}>
      {status === 'running' && <span className="pulse-dot" />}
      {status}
    </span>
  )
}

function PipelinePhase({ phase, status }: { phase: typeof PHASES[0]; status: string }) {
  const color = status === 'completed' ? 'var(--green)' :
    status === 'running' ? 'var(--cyan)' :
    status === 'failed' ? 'var(--red)' : 'var(--text-muted)'

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px',
      background: status === 'running' ? 'rgba(0,212,255,0.05)' :
        status === 'completed' ? 'rgba(0,229,160,0.03)' : 'transparent',
      borderRadius: 'var(--radius-sm)',
      border: `1px solid ${status === 'running' ? 'rgba(0,212,255,0.2)' :
        status === 'completed' ? 'rgba(0,229,160,0.1)' : 'transparent'}`,
      transition: 'all 0.3s',
    }}>
      <div style={{
        width: 36, height: 36, borderRadius: 8,
        background: status === 'completed' ? 'rgba(0,229,160,0.15)' :
          status === 'running' ? 'rgba(0,212,255,0.15)' : 'var(--bg-elevated)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: 18, flexShrink: 0,
        boxShadow: status === 'running' ? '0 0 12px rgba(0,212,255,0.3)' : 'none',
        transition: 'all 0.3s',
      }}>
        {status === 'completed' ? '✅' : phase.icon}
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontWeight: 600, fontSize: 13, color: color }}>{phase.label}</div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{phase.time}</div>
      </div>
      <StatusPill status={status} />
    </div>
  )
}

function MetricCard({ label, value, sub, color = 'var(--primary)' }: {
  label: string; value: string | number; sub?: string; color?: string
}) {
  return (
    <div className="card" style={{ textAlign: 'center', padding: '20px 16px' }}>
      <div className="metric-value" style={{ color }}>{value}</div>
      <div className="metric-label">{label}</div>
      {sub && <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>{sub}</div>}
    </div>
  )
}

export default function OverviewPage() {
  const [state, setState] = useState<PipelineState | null>(null)
  const [schedule, setSchedule] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [triggering, setTriggering] = useState(false)
  const [approving, setApproving] = useState(false)
  const [resetting, setResetting] = useState(false)
  const [previewVideoId, setPreviewVideoId] = useState<string | null>(null)
  const { isConnected, lastMessage } = useWebSocket()

  const loadData = useCallback(async () => {
    try {
      const [status, sched] = await Promise.all([
        fetchAPI<PipelineState>('/api/status'),
        fetchAPI<any>('/api/schedule'),
      ])
      setState(status)
      setSchedule(sched)
    } catch {
      // Ignore — API not ready yet
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { loadData() }, [loadData])

  useEffect(() => {
    if (!lastMessage) return
    if (lastMessage.type === 'state_sync' || lastMessage.type === 'phase_update' || lastMessage.type === 'pipeline_complete') {
      loadData()
    }
  }, [lastMessage, loadData])

  const triggerPipeline = async () => {
    setTriggering(true)
    try {
      await postAPI('/api/trigger')
      await loadData()
    } catch (e: any) {
      await loadData()
      alert(e.message)
    } finally {
      setTriggering(false)
    }
  }

  const approvePipeline = async () => {
    setApproving(true)
    try {
      await postAPI('/api/pipeline/approve')
      setTimeout(loadData, 1000)
    } catch (e: any) {
      alert(e.message)
    } finally {
      setApproving(false)
    }
  }

  const resetPipeline = async () => {
    if (!confirm('Are you sure you want to clear all pipeline data and start fresh? This deletes all generated media.')) {
      return
    }
    setResetting(true)
    try {
      await postAPI('/api/pipeline/reset')
      setTimeout(loadData, 1000)
    } catch (e: any) {
      alert(e.message)
    } finally {
      setResetting(false)
    }
  }

  const phases = state?.phases || {}
  const completedCount = Object.values(phases).filter(s => s === 'completed').length
  const today = new Date().toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata' })

  return (
    <div className="fade-in" style={{ maxWidth: 1200, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 32, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 28, fontWeight: 700, marginBottom: 4 }}>
            <span className="gradient-text">Pipeline Overview</span>
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            {today} · Zeal_into_myworld AI Automation
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <div style={{
              width: 7, height: 7, borderRadius: '50%',
              background: isConnected ? 'var(--green)' : 'var(--red)',
              boxShadow: isConnected ? '0 0 8px var(--green)' : 'none',
            }} />
            <span style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
              {isConnected ? 'Live' : 'Offline'}
            </span>
          </div>
          {state?.status === 'paused' && (
            <button
              className="btn btn-primary"
              onClick={approvePipeline}
              disabled={approving}
              style={{ background: 'var(--green)', color: '#000' }}
            >
              {approving ? '⏳ Publishing...' : '📤 Approve & Publish'}
            </button>
          )}
          {state?.status !== 'running' && state?.status !== 'paused' && (
            <button
              className="btn btn-primary"
              onClick={triggerPipeline}
              disabled={triggering}
              id="trigger-pipeline-btn"
            >
              {triggering ? '⏳ Starting...' : '▶ Run Now'}
            </button>
          )}
          {state?.status === 'running' && (
            <span className="status-pill running">
              <span className="pulse-dot" />
              Pipeline Running
            </span>
          )}
          {state?.status !== 'running' && (
            <button
              className="btn"
              onClick={resetPipeline}
              disabled={resetting}
              style={{ border: '1px solid var(--red)', color: 'var(--red)', background: 'transparent' }}
            >
              {resetting ? '⏳ Resetting...' : '🗑️ Clear Data'}
            </button>
          )}
        </div>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 28 }}>
        <MetricCard
          label="Pipeline Status"
          value={state?.status?.toUpperCase() || 'IDLE'}
          color={state?.status === 'completed' ? 'var(--green)' : state?.status === 'running' ? 'var(--cyan)' : 'var(--primary)'}
        />
        <MetricCard
          label="Phases Complete"
          value={`${completedCount}/7`}
          sub={`${state?.progress || 0}% done`}
          color="var(--primary)"
        />
        <MetricCard
          label="Videos Today"
          value={state?.videos?.length || 0}
          sub="Scheduled for 9 AM"
          color="var(--cyan)"
        />
        <MetricCard
          label="Next Run"
          value="7:00 AM"
          sub="IST Daily"
          color="var(--yellow)"
        />
      </div>

      {/* Progress Bar */}
      <div className="card" style={{ marginBottom: 28 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
          <span style={{ fontWeight: 600, fontSize: 13 }}>Daily Progress</span>
          <span style={{ color: 'var(--text-secondary)', fontSize: 13 }}>{state?.progress || 0}%</span>
        </div>
        <div className="progress-bar">
          <div className="progress-fill" style={{ width: `${state?.progress || 0}%` }} />
        </div>
      </div>

      {/* Pipeline Phases + Video Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
        {/* Phases */}
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{
            padding: '16px 20px',
            borderBottom: '1px solid var(--border)',
            fontFamily: 'var(--font-heading)',
            fontWeight: 600,
            fontSize: 14,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}>
            <span>🔄 Pipeline Phases</span>
            <StatusPill status={state?.status || 'idle'} />
          </div>
          <div style={{ padding: '12px 16px', display: 'flex', flexDirection: 'column', gap: 4 }}>
            {PHASES.map((phase) => (
              <PipelinePhase
                key={phase.key}
                phase={phase}
                status={phases[phase.key] || 'pending'}
              />
            ))}
          </div>
        </div>

        {/* Today's Videos */}
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{
            padding: '16px 20px',
            borderBottom: '1px solid var(--border)',
            fontFamily: 'var(--font-heading)',
            fontWeight: 600,
            fontSize: 14,
          }}>
            📺 Today&apos;s Videos
          </div>
          <div style={{ padding: '12px 16px', display: 'flex', flexDirection: 'column', gap: 12 }}>
            {state?.videos?.length === 0 && (
              <div style={{ textAlign: 'center', padding: '40px 20px', color: 'var(--text-muted)' }}>
                <div style={{ fontSize: 32, marginBottom: 8 }}>⏳</div>
                <div>Videos will appear after research phase</div>
              </div>
            )}
            {state?.videos?.map((video: any, i: number) => (
              <div key={video.video_id || i} style={{
                background: 'var(--bg-elevated)',
                borderRadius: 'var(--radius-sm)',
                padding: 14,
                border: '1px solid var(--border)',
              }}>
                <div style={{
                  display: 'flex', gap: 10, alignItems: 'flex-start', marginBottom: 10,
                }}>
                  {video.thumbnail_path ? (
                    <img
                      src={`${API_BASE}/api/media/thumbnail/${video.video_id}`}
                      alt={video.title}
                      style={{ width: 80, height: 45, borderRadius: 6, objectFit: 'cover', flexShrink: 0 }}
                      onError={(e: any) => { e.target.style.display = 'none' }}
                    />
                  ) : (
                    <div style={{
                      width: 80, height: 45, borderRadius: 6,
                      background: 'var(--bg-base)', flexShrink: 0,
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: 20,
                    }}>🎬</div>
                  )}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 600, fontSize: 12, lineHeight: 1.4, marginBottom: 4 }}>
                      {video.title}
                    </div>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <StatusPill status={video.publish_status || 'pending'} />
                      {video.duration_seconds > 0 && (
                        <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                          {Math.round(video.duration_seconds / 60)}m
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div style={{ display: 'flex', gap: 12, marginTop: 8, alignItems: 'center' }}>
                  <button 
                    onClick={() => setPreviewVideoId(video.video_id)}
                    className="btn btn-ghost" 
                    style={{ padding: '4px 8px', fontSize: 11 }}
                  >
                    👁️ Preview Video
                  </button>
                  {video.youtube_url && (
                    <a href={video.youtube_url} target="_blank" rel="noopener noreferrer"
                      style={{ fontSize: 11, color: 'var(--cyan)', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: 4 }}>
                      🔗 Open YouTube
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Logs */}
      <div className="card" style={{ marginTop: 24 }}>
        <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 14, marginBottom: 14 }}>
          📋 Recent Activity
        </div>
        <div style={{ maxHeight: 200, overflowY: 'auto' }}>
          {(state?.log?.slice(-10) || []).reverse().map((entry: any, i: number) => (
            <div key={i} className="log-entry">
              <span className="log-time">{entry.timestamp}</span>
              <span className={
                entry.level === 'ERROR' ? 'log-error' :
                entry.level === 'WARNING' ? 'log-warning' :
                entry.message?.includes('✅') ? 'log-success' :
                'log-info'
              }>{entry.message}</span>
            </div>
          ))}
          {(!state?.log || state.log.length === 0) && (
            <div style={{ color: 'var(--text-muted)', fontSize: 12, textAlign: 'center', padding: 20 }}>
              Pipeline logs will appear here when running...
            </div>
          )}
        </div>
      </div>
      {previewVideoId && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.85)', display: 'flex', alignItems: 'center',
          justifyContent: 'center', zIndex: 1000, padding: 20
        }} onClick={() => setPreviewVideoId(null)}>
          <div style={{
            background: 'var(--bg-elevated)', borderRadius: 12,
            border: '1px solid var(--border)', width: '100%', maxWidth: 800,
            overflow: 'hidden'
          }} onClick={(e) => e.stopPropagation()}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 600, fontSize: 15, fontFamily: 'var(--font-heading)' }}>Video Preview</span>
              <button onClick={() => setPreviewVideoId(null)} style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: 18 }}>×</button>
            </div>
            <div style={{ padding: 20, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
              <video 
                src={`${API_BASE}/api/media/video/${previewVideoId}`} 
                controls 
                autoPlay
                style={{ width: '100%', borderRadius: 8, maxHeight: 450, background: '#000' }} 
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
