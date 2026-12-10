'use client'

import { useState, useEffect } from 'react'
import { fetchAPI } from '@/lib/api'

function StatCard({ value, label, sub, trend, color = 'var(--primary)' }: any) {
  return (
    <div className="card" style={{ textAlign: 'center' }}>
      <div style={{
        fontFamily: 'var(--font-heading)', fontSize: 32, fontWeight: 700,
        color, marginBottom: 4,
      }}>{value}</div>
      <div style={{ fontSize: 11, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>{label}</div>
      {sub && <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 4 }}>{sub}</div>}
      {trend && <div style={{ fontSize: 11, color: trend > 0 ? 'var(--green)' : 'var(--red)', marginTop: 4 }}>
        {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
      </div>}
    </div>
  )
}

function VideoRow({ video }: { video: any }) {
  const ctr = video.ctr || 0
  return (
    <div style={{
      display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr 1fr',
      gap: 12, padding: '14px 20px', alignItems: 'center',
      borderBottom: '1px solid var(--border)',
      fontSize: 13, transition: 'background 0.15s',
    }}
    onMouseEnter={(e: any) => e.currentTarget.style.background = 'var(--bg-hover)'}
    onMouseLeave={(e: any) => e.currentTarget.style.background = 'transparent'}
    >
      <div>
        <div style={{ fontWeight: 600, marginBottom: 2, lineHeight: 1.4 }}>{video.title}</div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{video.published_at?.slice(0, 10)}</div>
      </div>
      <div style={{ color: 'var(--cyan)', fontWeight: 600 }}>
        {(video.views_7d || 0).toLocaleString()}
      </div>
      <div style={{ color: ctr > 6 ? 'var(--green)' : ctr > 4 ? 'var(--yellow)' : 'var(--red)', fontWeight: 600 }}>
        {ctr.toFixed(1)}%
      </div>
      <div style={{ color: 'var(--text-secondary)' }}>
        {video.avg_view_duration ? `${Math.round(video.avg_view_duration / 60)}m` : 'N/A'}
      </div>
      <div style={{ color: 'var(--green)' }}>
        +{video.subscribers_gained || 0}
      </div>
    </div>
  )
}

export default function AnalyticsPage() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchAPI<any>('/api/analytics')
      .then(d => { setData(d); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  const channel = data?.channel_overview || {}
  const topVideos = data?.top_videos || []
  const insights = data?.insights || []
  const recommendations = data?.recommendations || []

  return (
    <div className="fade-in" style={{ maxWidth: 1100, margin: '0 auto' }}>
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 26, fontWeight: 700 }}>
          <span className="gradient-text">Channel Analytics</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
          Performance metrics for {channel.channel_name || 'Zeal_into_myworld'}
        </p>
      </div>

      {loading && (
        <div style={{ textAlign: 'center', padding: 80, color: 'var(--text-muted)' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>📊</div>Loading analytics...
        </div>
      )}

      {!loading && (
        <>
          {/* Channel Stats */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 28 }}>
            <StatCard value={(channel.subscriber_count || 0).toLocaleString()} label="Subscribers" color="var(--primary)" />
            <StatCard value={(channel.total_views || 0).toLocaleString()} label="Total Views (7d)" color="var(--cyan)" />
            <StatCard value={channel.video_count || 0} label="Videos Published" color="var(--green)" />
            <StatCard value={`${topVideos.length > 0 ? (topVideos.reduce((a: number, v: any) => a + (v.ctr || 0), 0) / topVideos.length).toFixed(1) : '0.0'}%`} label="Avg CTR" color="var(--yellow)" />
          </div>

          {/* Top Videos Table + Insights */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: 24 }}>
            {/* Table */}
            <div className="card" style={{ padding: 0 }}>
              <div style={{
                padding: '16px 20px', borderBottom: '1px solid var(--border)',
                fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 14,
              }}>🏆 Top Performing Videos</div>

              {/* Table Header */}
              <div style={{
                display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr 1fr',
                gap: 12, padding: '10px 20px',
                fontSize: 10, color: 'var(--text-muted)',
                textTransform: 'uppercase', letterSpacing: '0.06em',
                borderBottom: '1px solid var(--border)',
                background: 'var(--bg-elevated)',
              }}>
                <span>Title</span>
                <span>Views (7d)</span>
                <span>CTR</span>
                <span>Avg. Duration</span>
                <span>Subs Gained</span>
              </div>

              {topVideos.length === 0 ? (
                <div style={{ textAlign: 'center', padding: '40px 20px', color: 'var(--text-muted)' }}>
                  No video data yet. Publish your first video!
                </div>
              ) : (
                topVideos.map((v: any, i: number) => <VideoRow key={i} video={v} />)
              )}
            </div>

            {/* Insights */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div className="card">
                <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 14, marginBottom: 14 }}>
                  💡 AI Insights
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {insights.map((insight: string, i: number) => (
                    <div key={i} style={{
                      padding: '10px 12px', background: 'var(--bg-elevated)',
                      borderRadius: 8, borderLeft: '2px solid var(--cyan)',
                      fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5,
                    }}>
                      {insight}
                    </div>
                  ))}
                  {insights.length === 0 && (
                    <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                      Insights will appear after your first video analytics are collected.
                    </div>
                  )}
                </div>
              </div>

              <div className="card">
                <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 600, fontSize: 14, marginBottom: 14 }}>
                  🎯 Recommendations
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {recommendations.map((rec: string, i: number) => (
                    <div key={i} style={{
                      display: 'flex', gap: 8, fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5,
                    }}>
                      <span style={{ color: 'var(--primary)', flexShrink: 0 }}>→</span>
                      <span>{rec}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
