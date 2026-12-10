'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useWebSocket } from '@/lib/api'
import { useState, useEffect } from 'react'

const NAV_ITEMS = [
  { href: '/', icon: '⚡', label: 'Overview' },
  { href: '/topics', icon: '🔍', label: 'Topics' },
  { href: '/scripts', icon: '📝', label: 'Scripts' },
  { href: '/videos', icon: '🎬', label: 'Videos' },
  { href: '/analytics', icon: '📊', label: 'Analytics' },
  { href: '/logs', icon: '📋', label: 'Logs' },
  { href: '/settings', icon: '⚙️', label: 'Settings' },
]

export default function Sidebar() {
  const pathname = usePathname()
  const { isConnected } = useWebSocket()
  const [time, setTime] = useState('')

  useEffect(() => {
    const update = () => {
      const now = new Date()
      setTime(now.toLocaleTimeString('en-US', {
        timeZone: 'Asia/Kolkata',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: true,
      }) + ' IST')
    }
    update()
    const interval = setInterval(update, 1000)
    return () => clearInterval(interval)
  }, [])

  return (
    <aside style={{
      width: 220,
      minHeight: '100vh',
      background: 'var(--bg-card)',
      borderRight: '1px solid var(--border)',
      display: 'flex',
      flexDirection: 'column',
      padding: '20px 12px',
      position: 'sticky',
      top: 0,
    }}>
      {/* Logo */}
      <div style={{ padding: '0 8px 24px', borderBottom: '1px solid var(--border)' }}>
        <div style={{
          fontFamily: 'var(--font-heading)',
          fontSize: 15,
          fontWeight: 700,
          color: 'var(--text-primary)',
          display: 'flex',
          alignItems: 'center',
          gap: 8,
        }}>
          <span style={{
            width: 32, height: 32, borderRadius: 8,
            background: 'linear-gradient(135deg, var(--primary), var(--cyan))',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 16,
          }}>📺</span>
          <div>
            <div style={{ fontSize: 13 }}>Zeal_into_myworld</div>
            <div style={{ fontSize: 11, color: 'var(--text-secondary)', fontWeight: 400 }}>AI Automation</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav style={{ flex: 1, marginTop: 16, display: 'flex', flexDirection: 'column', gap: 2 }}>
        {NAV_ITEMS.map((item) => {
          const isActive = pathname === item.href
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`nav-item ${isActive ? 'active' : ''}`}
            >
              <span style={{ fontSize: 16 }}>{item.icon}</span>
              <span>{item.label}</span>
            </Link>
          )
        })}
      </nav>

      {/* Status Footer */}
      <div style={{
        borderTop: '1px solid var(--border)',
        paddingTop: 16,
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{
            width: 6, height: 6, borderRadius: '50%',
            background: isConnected ? 'var(--green)' : 'var(--red)',
            boxShadow: isConnected ? '0 0 6px var(--green)' : '0 0 6px var(--red)',
          }} />
          <span style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
            {isConnected ? 'Connected' : 'Reconnecting...'}
          </span>
        </div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
          {time}
        </div>
        <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>
          AGY SDK 2.0 · OpenRouter
        </div>
      </div>
    </aside>
  )
}
