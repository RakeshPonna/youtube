'use client'

import { useState, useEffect } from 'react'
import { fetchAPI } from '@/lib/api'

export default function ScriptsPage() {
  const [data, setData] = useState<any>(null)
  const [selected, setSelected] = useState<any>(null)
  const [section, setSection] = useState<string>('hook')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchAPI<any>('/api/scripts')
      .then(d => { setData(d); if (d.scripts?.length) setSelected(d.scripts[0]); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  const SECTIONS = [
    { key: 'hook', label: '⚡ Hook', time: '0:00–0:30' },
    { key: 'intro', label: '👋 Intro', time: '0:30–1:00' },
    { key: 'main_content', label: '📚 Main', time: '1:00–8:00' },
    { key: 'impact_analysis', label: '💥 Impact', time: '8:00–9:30' },
    { key: 'outro', label: '🔚 Outro', time: '9:30–10:00' },
  ]

  return (
    <div className="fade-in" style={{ maxWidth: 1100, margin: '0 auto' }}>
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 26, fontWeight: 700 }}>
          <span className="gradient-text">Video Scripts</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
          {data?.date || 'Today'} · {data?.count || 0} scripts generated
        </p>
      </div>

      {loading && (
        <div style={{ textAlign: 'center', padding: 80, color: 'var(--text-muted)' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>📝</div>Loading scripts...
        </div>
      )}

      {!loading && data?.scripts?.length === 0 && (
        <div className="card" style={{ textAlign: 'center', padding: 80 }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>📝</div>
          <div style={{ fontFamily: 'var(--font-heading)', fontSize: 18, fontWeight: 600, marginBottom: 8 }}>No Scripts Yet</div>
          <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Scripts will be generated after the research phase completes.
          </div>
        </div>
      )}

      {data?.scripts?.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: '260px 1fr', gap: 24 }}>
          {/* Script List */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {data.scripts.map((s: any, i: number) => (
              <div
                key={s.video_id || i}
                onClick={() => { setSelected(s); setSection('hook') }}
                style={{
                  padding: 14, borderRadius: 'var(--radius)',
                  border: `1px solid ${selected?.video_id === s.video_id ? 'var(--border-bright)' : 'var(--border)'}`,
                  background: selected?.video_id === s.video_id ? 'var(--primary-dim)' : 'var(--bg-card)',
                  cursor: 'pointer', transition: 'all 0.15s',
                }}
              >
                <div style={{
                  display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6,
                }}>
                  <span style={{
                    width: 22, height: 22, borderRadius: 4,
                    background: selected?.video_id === s.video_id ? 'var(--primary)' : 'var(--bg-elevated)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: 11, fontWeight: 700, flexShrink: 0, color: 'white',
                  }}>
                    {i + 1}
                  </span>
                  <span style={{ fontSize: 12, fontWeight: 600, lineHeight: 1.3 }}>{s.title}</span>
                </div>
                <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>
                  {s.total_word_count || 0} words · {s.date}
                </div>
              </div>
            ))}
          </div>

          {/* Script Viewer */}
          {selected && (
            <div>
              <div className="card" style={{ marginBottom: 16 }}>
                <h2 style={{ fontFamily: 'var(--font-heading)', fontSize: 18, fontWeight: 700, marginBottom: 8 }}>
                  {selected.title}
                </h2>
                <div style={{ display: 'flex', gap: 16, fontSize: 12, color: 'var(--text-secondary)' }}>
                  <span>📊 {selected.total_word_count || 0} words</span>
                  <span>⏱️ ~{Math.round((selected.total_word_count || 0) / 150)} min read</span>
                  <span>📅 {selected.date}</span>
                </div>
              </div>

              {/* Section Tabs */}
              <div style={{ display: 'flex', gap: 6, marginBottom: 16, flexWrap: 'wrap' }}>
                {SECTIONS.map(s => (
                  <button
                    key={s.key}
                    className={`btn ${section === s.key ? 'btn-primary' : 'btn-ghost'}`}
                    onClick={() => setSection(s.key)}
                    style={{ fontSize: 11, padding: '6px 12px' }}
                  >
                    {s.label}
                    <span style={{ opacity: 0.6, marginLeft: 4 }}>{s.time}</span>
                  </button>
                ))}
              </div>

              <div className="card" style={{ background: 'var(--bg-elevated)' }}>
                <div style={{
                  fontFamily: 'var(--font-mono)', fontSize: 13, lineHeight: 1.9,
                  color: 'var(--text-primary)', whiteSpace: 'pre-wrap',
                  maxHeight: '50vh', overflowY: 'auto',
                }}>
                  {selected.sections?.[section] || 'No content for this section.'}
                </div>
              </div>

              {/* Tags + Description */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginTop: 16 }}>
                <div className="card">
                  <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 10, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Tags</div>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    {selected.tags?.slice(0, 15).map((tag: string, i: number) => (
                      <span key={i} className="tag">{tag}</span>
                    ))}
                  </div>
                </div>
                <div className="card">
                  <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 10, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Chapters</div>
                  {selected.chapter_timestamps?.map((ch: any, i: number) => (
                    <div key={i} style={{ display: 'flex', gap: 10, fontSize: 12, marginBottom: 4 }}>
                      <span style={{ color: 'var(--primary)', fontFamily: 'var(--font-mono)', minWidth: 36 }}>{ch.time}</span>
                      <span style={{ color: 'var(--text-secondary)' }}>{ch.title}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
