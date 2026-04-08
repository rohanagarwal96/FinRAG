import { useEffect, useRef, useState } from 'react'
import keycloak from '../auth/keycloak.js'
import './SessionSidebar.css'

function groupByDate(sessions) {
  const groups = { Today: [], Yesterday: [], 'Previous 7 days': [], Older: [] }
  const now = new Date()
  const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const yesterdayStart = new Date(todayStart - 86400000)
  const weekStart = new Date(todayStart - 6 * 86400000)

  for (const s of sessions) {
    const d = new Date(s.updated_at)
    if (d >= todayStart) groups['Today'].push(s)
    else if (d >= yesterdayStart) groups['Yesterday'].push(s)
    else if (d >= weekStart) groups['Previous 7 days'].push(s)
    else groups['Older'].push(s)
  }
  return groups
}

export default function SessionSidebar({
  sessions,
  activeSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  loading,
}) {
  const [editingId, setEditingId] = useState(null)
  const [editValue, setEditValue] = useState('')
  const [collapsed, setCollapsed] = useState(false)
  const inputRef = useRef(null)

  useEffect(() => {
    if (editingId && inputRef.current) inputRef.current.focus()
  }, [editingId])

  const startEdit = (e, session) => {
    e.stopPropagation()
    setEditingId(session.session_id)
    setEditValue(session.title)
  }

  const commitEdit = (session) => {
    if (editValue.trim() && editValue.trim() !== session.title) {
      onSelectSession(session.session_id, { renameTitle: editValue.trim() })
    }
    setEditingId(null)
  }

  const grouped = groupByDate(sessions)

  const username =
    keycloak.tokenParsed?.preferred_username ||
    keycloak.tokenParsed?.email ||
    'User'

  return (
    <>
      <div className={`sidebar${collapsed ? ' collapsed' : ''}`}>
        <div className="sidebar-top">
          <button
            className="sidebar-new-chat"
            onClick={onNewChat}
            title="New chat"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            {!collapsed && <span>New Chat</span>}
          </button>
          <button
            className="sidebar-collapse-btn"
            onClick={() => setCollapsed(c => !c)}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              {collapsed
                ? <><polyline points="9 18 15 12 9 6"/></>
                : <><polyline points="15 18 9 12 15 6"/></>
              }
            </svg>
          </button>
        </div>

        {!collapsed && (
          <div className="sidebar-sessions">
            {loading && (
              <div className="sidebar-loading">
                <div className="sidebar-skeleton" /><div className="sidebar-skeleton short" /><div className="sidebar-skeleton" />
              </div>
            )}

            {!loading && sessions.length === 0 && (
              <div className="sidebar-empty">No past sessions yet.</div>
            )}

            {!loading && Object.entries(grouped).map(([label, group]) =>
              group.length === 0 ? null : (
                <div key={label} className="sidebar-group">
                  <span className="sidebar-group-label">{label}</span>
                  {group.map(session => (
                    <div
                      key={session.session_id}
                      className={`sidebar-item${session.session_id === activeSessionId ? ' active' : ''}`}
                      onClick={() => onSelectSession(session.session_id)}
                    >
                      {editingId === session.session_id ? (
                        <input
                          ref={inputRef}
                          className="sidebar-rename-input"
                          value={editValue}
                          onChange={e => setEditValue(e.target.value)}
                          onBlur={() => commitEdit(session)}
                          onKeyDown={e => {
                            if (e.key === 'Enter') commitEdit(session)
                            if (e.key === 'Escape') setEditingId(null)
                          }}
                          onClick={e => e.stopPropagation()}
                        />
                      ) : (
                        <>
                          <span className="sidebar-item-title">{session.title}</span>
                          <span className="sidebar-item-meta">
                            {session.file_count} file{session.file_count !== 1 ? 's' : ''}
                          </span>
                          <div className="sidebar-item-actions">
                            <button
                              title="Rename"
                              onClick={e => startEdit(e, session)}
                            >
                              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
                              </svg>
                            </button>
                            <button
                              title="Delete"
                              className="delete-btn"
                              onClick={e => { e.stopPropagation(); onDeleteSession(session.session_id) }}
                            >
                              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>
                              </svg>
                            </button>
                          </div>
                        </>
                      )}
                    </div>
                  ))}
                </div>
              )
            )}
          </div>
        )}

        <div className="sidebar-footer">
          {!collapsed && (
            <div className="sidebar-user">
              <div className="sidebar-user-avatar">{username[0].toUpperCase()}</div>
              <div className="sidebar-user-info">
                <span className="sidebar-user-name">{username}</span>
              </div>
            </div>
          )}
          <button
            className="sidebar-logout-btn"
            title="Sign out"
            onClick={() => keycloak.logout({ redirectUri: window.location.origin })}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>
            </svg>
            {!collapsed && <span>Sign out</span>}
          </button>
        </div>
      </div>
    </>
  )
}
