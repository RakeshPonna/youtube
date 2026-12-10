'use client'

import { useState, useEffect } from 'react'
import { fetchAPI } from '@/lib/api'

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export default function VideosPage() {
  const [data, setData] = useState<any>(null)
  const [selected, setSelected] = useState<any>(null)
  const [tab, setTab] = useState<'info' | 'video' | 'thumbnail' | 'audio'>('info')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchAPI<any>('/api/videos')
      .then(d => { setData(d); if (d.videos?.length) setSelected(d.videos[0]); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  return (
    <div className="fade-in" style={{ maxWidth: 1100, margin: '0 auto' }}>
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 26, fontWeight: 700 }}>
          <span className="gradient-text">Video Library</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
          All generated and published videos with previews
        </p>
      </div>

      {loading && (
        <div style={{ textAlign: 'center', padding: 80, color: 'var(--text-muted)' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>🎬</div>Loading...
        </div>
      )}

      {!loading && data?.videos?.length === 0 && (
        <div className="card" style={{ textAlign: 'center', padding: 80 }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>🎬</div>
          <div style={{ fontFamily: 'var(--font-heading)', fontSize: 18, fontWeight: 600, marginBottom: 8 }}>No Videos Yet</div>
          <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Videos will appear after the pipeline runs and renders content.
          </div>
        </div>
      )}

      {data?.videos?.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: 24 }}>
          {/* Video List */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {data.videos.map((v: any, i: number) => (
              <div
                key={v.video_id || i}
                onClick={() => setSelected(v)}
                style={{
                  cursor: 'pointer', borderRadius: 'var(--radius)',
                  border: `1px solid ${selected?.video_id === v.video_id ? 'var(--border-bright)' : 'var(--border)'}`,
                  overflow: 'hidden', background: 'var(--bg-card)',
                  transition: 'all 0.15s',
                }}
              >
                <div style={{ position: 'relative', height: 120 }}>
                  <img
                    src={`${API_BASE}/api/media/thumbnail/${v.video_id}`}
                    alt={v.title}
                    style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                    onError={(e: any) => {
                      e.target.style.display = 'none'
                      e.target.parentElement.style.background = 'var(--bg-elevated)'
                    }}
                  />
                  <div style={{
                    position: 'absolute', bottom: 6, right: 6,
                    background: 'rgba(0,0,0,0.8)', borderRadius: 4,
                    padding: '2px 6px', fontSize: 10, color: 'white',
                  }}>
                    {v.duration_seconds ? `${Math.round(v.duration_seconds / 60)}:${String(v.duration_seconds % 60).padStart(2, '0')}` : '--:--'}
                  </div>
                </div>
                <div style={{ padding: '10px 12px' }}>
                  <div style={{ fontSize: 12, fontWeight: 600, lineHeight: 1.4, marginBottom: 6 }}>
                    {v.title}
                  </div>
                  <span className={`status-pill ${v.publish_status}`} style={{ fontSize: 9 }}>
                    {v.publish_status || 'pending'}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Video Detail */}
          {selected && (
            <div>
              {/* Tabs */}
              <div style={{ display: 'flex', gap: 4, marginBottom: 16 }}>
                {(['info', 'video', 'thumbnail', 'audio'] as const).map(t => (
                  <button
                    key={t}
                    className={`btn ${tab === t ? 'btn-primary' : 'btn-ghost'}`}
                    onClick={() => setTab(t)}
                    style={{ fontSize: 12 }}
                  >
                    {t === 'info' ? '📋 Info' : t === 'video' ? '🎬 Video' : t === 'thumbnail' ? '🖼️ Thumbnails' : '🎙️ Audio'}
                  </button>
                ))}
              </div>

              {tab === 'info' && (
                <div className="card">
                  <h2 style={{ fontFamily: 'var(--font-heading)', fontSize: 20, fontWeight: 700, marginBottom: 16 }}>
                    {selected.title}
                  </h2>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 20 }}>
                    {[
                      ['Status', selected.publish_status || 'N/A'],
                      ['Video ID', selected.video_id || 'N/A'],
                      ['Duration', selected.duration_seconds ? `${Math.round(selected.duration_seconds / 60)} min` : 'N/A'],
                      ['File Size', selected.video_size_mb ? `${selected.video_size_mb} MB` : 'N/A'],
                    ].map(([label, value]) => (
                      <div key={label} style={{ padding: 12, background: 'var(--bg-elevated)', borderRadius: 8 }}>
                        <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 4 }}>{label}</div>
                        <div style={{ fontSize: 13, fontWeight: 600 }}>{value}</div>
                      </div>
                    ))}
                  </div>

                  {selected.youtube_url && (
                    <a href={selected.youtube_url} target="_blank" rel="noopener noreferrer"
                      className="btn btn-primary" style={{ display: 'inline-flex', marginBottom: 16 }}>
                      📺 View on YouTube
                    </a>
                  )}

                  <div style={{ marginBottom: 12 }}>
                    <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 8, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                      Tags
                    </div>
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      {selected.tags?.slice(0, 12).map((tag: string, i: number) => (
                        <span key={i} className="tag">{tag}</span>
                      ))}
                    </div>
                  </div>

                  {selected.sections?.hook && (
                    <div style={{ padding: '12px 16px', background: 'var(--bg-elevated)', borderRadius: 8, borderLeft: '3px solid var(--primary)' }}>
                      <div style={{ fontSize: 11, color: 'var(--primary)', fontWeight: 600, marginBottom: 6 }}>HOOK</div>
                      <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                        {selected.sections.hook?.slice(0, 300)}...
                      </p>
                    </div>
                  )}
                </div>
              )}

              {tab === 'video' && (
                <div className="card">
                  <h3 style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, marginBottom: 16 }}>
                    🎬 Video Preview
                  </h3>
                  <video
                    controls
                    style={{ width: '100%', borderRadius: 8, marginBottom: 16, background: '#000' }}
                    src={`${API_BASE}/api/media/video/${selected.video_id}`}
                  />
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                    File Path: {selected.video_path || selected.final_video_path || 'N/A'}
                  </div>
                </div>
              )}

              {tab === 'thumbnail' && (
                <div className="card">
                  <h3 style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, marginBottom: 16 }}>
                    A/B Thumbnail Variants
                  </h3>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                    {['A', 'B'].map(variant => (
                      <div key={variant} style={{ textAlign: 'center' }}>
                        <div style={{
                          background: 'var(--bg-elevated)', borderRadius: 8, overflow: 'hidden',
                          border: '1px solid var(--border)', marginBottom: 8,
                        }}>
                          <img
                            src={`${API_BASE}/api/media/thumbnail/${selected.video_id}?variant=${variant}`}
                            alt={`Thumbnail ${variant}`}
                            style={{ width: '100%', aspectRatio: '16/9', objectFit: 'cover' }}
                            onError={(e: any) => {
                              e.target.src = ''
                              e.target.style.display = 'none'
                            }}
                          />
                        </div>
                        <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Variant {variant}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {tab === 'audio' && (
                <div className="card">
                  <h3 style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, marginBottom: 16 }}>
                    🎙️ Voiceover Audio Preview
                  </h3>
                  <audio
                    controls
                    style={{ width: '100%', marginBottom: 16 }}
                    src={`${API_BASE}/api/media/audio/${selected.video_id}`}
                  />
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                    Generated with gTTS (Google Text-to-Speech) · {
                      selected.duration_seconds ? `${Math.round(selected.duration_seconds / 60)} min ${selected.duration_seconds % 60}s` : 'Duration N/A'
                    }
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
