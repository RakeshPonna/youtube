'use client'

import { useState, useEffect } from 'react'
import { fetchAPI } from '@/lib/api'

interface Topic {
  rank: number
  title: string
  topic_summary: string
  why_selected: string
  search_keywords: string[]
  viral_score: number
  freshness_score: number
  sources: string[]
  estimated_duration_minutes: number
  thumbnail_concept: string
}

function ScoreBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div style={{ marginBottom: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4, fontSize: 11, color: 'var(--text-secondary)' }}>
        <span>{label}</span>
        <span style={{ color, fontWeight: 600 }}>{value}/100</span>
      </div>
      <div className="progress-bar" style={{ height: 6 }}>
        <div style={{
          height: '100%', width: `${value}%`,
          background: `linear-gradient(90deg, ${color}, ${color}88)`,
          borderRadius: 3, transition: 'width 0.8s ease',
          boxShadow: `0 0 8px ${color}55`,
        }} />
      </div>
    </div>
  )
}

export default function TopicsPage() {
  const [data, setData] = useState<{ topics: Topic[]; date: string } | null>(null)
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<number>(0)

  useEffect(() => {
    fetchAPI<any>('/api/topics')
      .then(d => { setData(d); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  const topic = data?.topics?.[selected]

  return (
    <div className="fade-in" style={{ maxWidth: 1100, margin: '0 auto' }}>
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 26, fontWeight: 700 }}>
          <span className="gradient-text">Selected Topics</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
          {data?.date || 'Today'} · Top 3 YouTube-viable topics selected by AI research
        </p>
      </div>

      {loading && (
        <div style={{ textAlign: 'center', padding: 80, color: 'var(--text-muted)' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>🔍</div>
          <div>Loading topics...</div>
        </div>
      )}

      {!loading && (!data?.topics || data.topics.length === 0) && (
        <div className="card" style={{ textAlign: 'center', padding: 80 }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>🔍</div>
          <div style={{ fontFamily: 'var(--font-heading)', fontSize: 18, fontWeight: 600, marginBottom: 8 }}>
            No Topics Yet
          </div>
          <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Topics will appear after the research phase runs at 7:00 AM IST.
          </div>
        </div>
      )}

      {data?.topics && data.topics.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: 24 }}>
          {/* Topic List */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {data.topics.map((t, i) => (
              <div
                key={i}
                onClick={() => setSelected(i)}
                style={{
                  padding: 16,
                  borderRadius: 'var(--radius)',
                  border: `1px solid ${selected === i ? 'var(--border-bright)' : 'var(--border)'}`,
                  background: selected === i ? 'var(--primary-dim)' : 'var(--bg-card)',
                  cursor: 'pointer', transition: 'all 0.15s',
                }}
              >
                <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start', marginBottom: 8 }}>
                  <div style={{
                    width: 28, height: 28, borderRadius: 6,
                    background: selected === i ? 'var(--primary)' : 'var(--bg-elevated)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: 13, fontWeight: 700, flexShrink: 0,
                    color: selected === i ? 'white' : 'var(--text-secondary)',
                  }}>
                    #{t.rank}
                  </div>
                  <div style={{ flex: 1, fontSize: 12, fontWeight: 600, lineHeight: 1.4 }}>
                    {t.title}
                  </div>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <div style={{ fontSize: 10, color: 'var(--cyan)' }}>🔥 {t.viral_score}</div>
                  <div style={{ fontSize: 10, color: 'var(--green)' }}>⚡ {t.freshness_score}</div>
                  <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>~{t.estimated_duration_minutes}m</div>
                </div>
              </div>
            ))}
          </div>

          {/* Topic Detail */}
          {topic && (
            <div className="card">
              <div style={{ marginBottom: 20 }}>
                <div style={{
                  display: 'inline-flex', alignItems: 'center', gap: 8,
                  padding: '4px 10px', borderRadius: 4,
                  background: 'var(--primary-dim)', color: 'var(--primary)',
                  fontSize: 11, fontWeight: 700, marginBottom: 10,
                }}>
                  RANK #{topic.rank} PICK
                </div>
                <h2 style={{ fontFamily: 'var(--font-heading)', fontSize: 22, fontWeight: 700, lineHeight: 1.3, marginBottom: 12 }}>
                  {topic.title}
                </h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: 13, lineHeight: 1.7 }}>
                  {topic.topic_summary}
                </p>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 12, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                    Scores
                  </div>
                  <ScoreBar label="Viral Potential" value={topic.viral_score} color="var(--red)" />
                  <ScoreBar label="Freshness" value={topic.freshness_score} color="var(--cyan)" />
                  <ScoreBar label="Duration Potential" value={Math.min(100, (topic.estimated_duration_minutes / 12) * 100)} color="var(--green)" />
                </div>
                <div>
                  <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 12, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                    Why Selected
                  </div>
                  <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
                    {topic.why_selected}
                  </p>
                </div>
              </div>

              <div style={{ marginBottom: 16 }}>
                <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 8, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                  Search Keywords
                </div>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {topic.search_keywords?.map((kw, i) => (
                    <span key={i} className="tag">{kw}</span>
                  ))}
                </div>
              </div>

              <div style={{
                padding: '12px 16px', borderRadius: 'var(--radius-sm)',
                background: 'var(--bg-elevated)', border: '1px solid var(--border)',
              }}>
                <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 6, color: 'var(--yellow)' }}>
                  🖼️ Thumbnail Concept
                </div>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                  {topic.thumbnail_concept || 'Futuristic dark tech visual with bold headline text'}
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
