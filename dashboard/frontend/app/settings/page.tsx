'use client'

import { useState, useEffect } from 'react'
import { fetchAPI, postAPI } from '@/lib/api'

function ConfigRow({ label, value, icon }: { label: string; value: string; icon?: string }) {
  return (
    <div style={{
      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
      padding: '12px 0', borderBottom: '1px solid var(--border)',
      fontSize: 13,
    }}>
      <span style={{ color: 'var(--text-secondary)' }}>
        {icon && <span style={{ marginRight: 8 }}>{icon}</span>}
        {label}
      </span>
      <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{value}</span>
    </div>
  )
}

export default function SettingsPage() {
  const [config, setConfig] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [autoPublish, setAutoPublish] = useState(false)

  useEffect(() => {
    fetchAPI<any>('/api/config')
      .then(d => { 
        setConfig(d)
        setAutoPublish(d?.youtube?.auto_publish_to_youtube || false)
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])

  const handleToggleAutoPublish = async (checked: boolean) => {
    setAutoPublish(checked)
    try {
      await postAPI('/api/config/auto_publish', { auto_publish: checked })
    } catch (e: any) {
      alert('Failed to save setting: ' + e.message)
      setAutoPublish(!checked)
    }
  }

  return (
    <div className="fade-in" style={{ maxWidth: 900, margin: '0 auto' }}>
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 26, fontWeight: 700 }}>
          <span className="gradient-text">System Settings</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
          Channel configuration and automation parameters
        </p>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>Loading...</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* Channel Info */}
          <div className="card">
            <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 15, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{
                width: 32, height: 32, borderRadius: 8, background: 'linear-gradient(135deg, var(--primary), var(--cyan))',
                display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16,
              }}>📺</span>
              Channel Identity
            </div>
            <ConfigRow label="Channel Name" value={config?.channel?.name || 'Zeal_into_myworld'} icon="🏷️" />
            <ConfigRow label="Channel Type" value={config?.channel?.type || 'GENERAL_TECH_AI'} icon="📌" />
            <ConfigRow label="Tagline" value={config?.channel?.tagline || 'N/A'} icon="💬" />
            <ConfigRow label="Language" value={config?.channel?.language?.toUpperCase() || 'EN'} icon="🌍" />
          </div>

          {/* Topic Niches */}
          <div className="card">
            <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 15, marginBottom: 16 }}>
              🎯 Topic Niches
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
              {(config?.niches || []).map((n: string, i: number) => (
                <span key={i} style={{
                  padding: '6px 14px', borderRadius: 100,
                  background: 'var(--primary-dim)', color: 'var(--primary)',
                  border: '1px solid rgba(108,99,255,0.3)', fontSize: 12, fontWeight: 500,
                }}>{n.replace(/_/g, ' ')}</span>
              ))}
            </div>
            <div style={{ fontWeight: 600, fontSize: 12, color: 'var(--text-secondary)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
              Focus Topics
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {(config?.topics_focus || []).map((t: string, i: number) => (
                <div key={i} style={{ fontSize: 12, color: 'var(--text-secondary)', display: 'flex', gap: 8 }}>
                  <span style={{ color: 'var(--primary)' }}>•</span>{t}
                </div>
              ))}
            </div>
          </div>

          {/* Schedule */}
          <div className="card">
            <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 15, marginBottom: 16 }}>
              ⏰ Automation Schedule
            </div>
            {[
              ['Research Start', config?.schedule?.research_time || '7:00 AM', '🔍'],
              ['Render Deadline', config?.schedule?.render_deadline || '8:15 AM', '🎬'],
              ['YouTube Publish', config?.schedule?.upload_time || '9:00 AM', '📤'],
              ['Videos Per Day', `${config?.schedule?.videos_per_day || 3} videos`, '🎥'],
              ['Timezone', config?.schedule?.timezone || 'Asia/Kolkata', '🌏'],
            ].map(([label, value, icon]) => (
              <ConfigRow key={label as string} label={label as string} value={value as string} icon={icon as string} />
            ))}
          </div>

          {/* Publish Settings */}
          <div className="card">
            <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 15, marginBottom: 16 }}>
              📤 Publish Settings
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 0' }}>
              <div>
                <span style={{ fontSize: 13, color: 'var(--text-primary)', fontWeight: 500 }}>Auto-Publish to YouTube</span>
                <p style={{ fontSize: 11, color: 'var(--text-secondary)', margin: '4px 0 0 0' }}>
                  If disabled, the pipeline pauses after rendering to await manual validation and approval.
                </p>
              </div>
              <input 
                type="checkbox" 
                checked={autoPublish} 
                onChange={(e) => handleToggleAutoPublish(e.target.checked)}
                style={{ width: 20, height: 20, cursor: 'pointer', accentColor: 'var(--primary)' }}
              />
            </div>
          </div>

          {/* Voice Settings */}
          <div className="card">
            <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 15, marginBottom: 16 }}>
              🎙️ Voiceover Settings
            </div>
            <ConfigRow label="Engine" value={config?.voice?.engine || 'gTTS'} icon="🔊" />
            <ConfigRow label="Language" value={config?.voice?.language || 'English'} icon="🌍" />
            <ConfigRow label="Accent" value={`TLD: ${config?.voice?.tld || 'com (US)'}`} icon="🎤" />
            <ConfigRow label="Speed" value={`${config?.voice?.speed_adjustment || '1.15'}x`} icon="⚡" />
          </div>

          {/* API Status */}
          <div className="card">
            <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 15, marginBottom: 16 }}>
              🔑 API Configuration
            </div>
            {[
              ['OpenRouter API', 'Configured', '✅'],
              ['Gemini API (AGY)', 'Configured', '✅'],
              ['ElevenLabs', 'Not Used (gTTS)', '⚪'],
              ['YouTube API', 'MOCK Mode', '🔄'],
            ].map(([service, status, icon]) => (
              <div key={service as string} style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                padding: '10px 0', borderBottom: '1px solid var(--border)', fontSize: 13,
              }}>
                <span style={{ color: 'var(--text-secondary)' }}>{service}</span>
                <span style={{
                  display: 'flex', alignItems: 'center', gap: 6,
                  color: status === 'Configured' ? 'var(--green)' : status === 'MOCK Mode' ? 'var(--yellow)' : 'var(--text-muted)',
                  fontWeight: 500,
                }}>
                  {icon} {status}
                </span>
              </div>
            ))}
            <div style={{ marginTop: 14, padding: '10px 14px', background: 'var(--bg-elevated)', borderRadius: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
              💡 To switch to real YouTube uploads, set <code style={{ color: 'var(--primary)', fontFamily: 'var(--font-mono)' }}>YOUTUBE_MODE=REAL</code> in your <code style={{ color: 'var(--cyan)', fontFamily: 'var(--font-mono)' }}>.env</code> file and add OAuth credentials.
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
