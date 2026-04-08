import { useState, useEffect, useCallback } from 'react'
import Header from './components/Header.jsx'
import UploadZone from './components/UploadZone.jsx'
import SummaryPanel from './components/SummaryPanel.jsx'
import ChatWindow from './components/ChatWindow.jsx'
import SessionSidebar from './components/SessionSidebar.jsx'
import {
  createSession,
  deleteSession,
  uploadFiles,
  getSummary,
  sendChat,
  listSessions,
  getSessionHistory,
  patchSessionTitle,
} from './api/client.js'
import './App.css'

export default function App() {
  // ── Session list ───────────────────────────────────────────────────────────
  const [sessions, setSessions] = useState([])
  const [sessionsLoading, setSessionsLoading] = useState(true)

  // ── Active session ─────────────────────────────────────────────────────────
  const [sessionId, setSessionId] = useState(null)
  const [uploadedFiles, setUploadedFiles] = useState([])
  const [uploadStatus, setUploadStatus] = useState('idle')
  const [uploadError, setUploadError] = useState(null)
  const [summary, setSummary] = useState(null)
  const [summaryLoading, setSummaryLoading] = useState(false)
  const [messages, setMessages] = useState([])
  const [chatLoading, setChatLoading] = useState(false)

  // ── Load session list on mount ─────────────────────────────────────────────
  const refreshSessionList = useCallback(async () => {
    try {
      const list = await listSessions()
      setSessions(list)
    } catch (err) {
      console.error('Failed to load sessions:', err)
    } finally {
      setSessionsLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshSessionList()
  }, [refreshSessionList])

  // ── Reset active-session view ──────────────────────────────────────────────
  const resetView = useCallback(() => {
    setUploadedFiles([])
    setUploadStatus('idle')
    setUploadError(null)
    setSummary(null)
    setMessages([])
  }, [])

  // ── Start a brand-new chat ─────────────────────────────────────────────────
  const handleNewChat = useCallback(async () => {
    resetView()
    try {
      const data = await createSession()
      setSessionId(data.session_id)
      // Optimistically add to sidebar
      setSessions(prev => [{
        session_id: data.session_id,
        title: 'New Chat',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        file_count: 0,
      }, ...prev])
    } catch (err) {
      console.error('Failed to create session:', err)
    }
  }, [resetView])

  // ── Load an existing session from the sidebar ──────────────────────────────
  const handleSelectSession = useCallback(async (selectedId, opts = {}) => {
    if (opts.renameTitle) {
      await patchSessionTitle(selectedId, opts.renameTitle).catch(() => {})
      setSessions(prev =>
        prev.map(s => s.session_id === selectedId ? { ...s, title: opts.renameTitle } : s)
      )
      if (selectedId !== sessionId) return
    }

    if (selectedId === sessionId && !opts.renameTitle) return

    resetView()
    setSessionId(selectedId)

    try {
      const data = await getSessionHistory(selectedId)

      // Restore files
      setUploadedFiles(data.files.map(f => ({
        filename: f.filename,
        size: f.file_size,
        chunks: f.chunks,
      })))

      // Restore summary
      if (data.summary) {
        setSummary(data.summary)
      }

      // Restore chat messages
      setMessages(data.messages)

      // If there were files, mark as ready
      if (data.files.length > 0) {
        setUploadStatus('ready')
      }
    } catch (err) {
      console.error('Failed to load session:', err)
    }
  }, [sessionId, resetView])

  // ── Delete a session ────────────────────────────────────────────────────────
  const handleDeleteSession = useCallback(async (targetId) => {
    await deleteSession(targetId).catch(() => {})
    setSessions(prev => prev.filter(s => s.session_id !== targetId))
    if (targetId === sessionId) {
      resetView()
      setSessionId(null)
    }
  }, [sessionId, resetView])

  // ── File upload ────────────────────────────────────────────────────────────
  const handleUpload = useCallback(async (files) => {
    if (!sessionId) return

    setUploadError(null)
    setUploadStatus('parsing')

    let data
    try {
      data = await uploadFiles(sessionId, files)
    } catch (err) {
      if (err.message.includes('Session not found')) {
        await handleNewChat()
        return
      }
      setUploadStatus('error')
      setUploadError(err.message)
      return
    }

    setUploadStatus('embedding')

    const successFiles = data.results.filter(r => !r.error)
    const failedFiles = data.results.filter(r => r.error)

    if (successFiles.length > 0) {
      setUploadedFiles(prev => [
        ...prev,
        ...successFiles.map(r => ({ filename: r.filename, size: r.size, chunks: r.chunks })),
      ])
      // Update sidebar file count + title
      await refreshSessionList()
    }

    if (successFiles.length === 0) {
      setUploadStatus('error')
      setUploadError(failedFiles.map(f => `${f.filename}: ${f.error}`).join('\n'))
      return
    }

    setUploadStatus('ready')

    // Fetch summary
    setSummaryLoading(true)
    try {
      const summaryData = await getSummary(sessionId)
      setSummary(summaryData)
    } catch (err) {
      console.error('Summary error:', err)
    } finally {
      setSummaryLoading(false)
    }

    return failedFiles
  }, [sessionId, handleNewChat, refreshSessionList])

  // ── Send a chat message ────────────────────────────────────────────────────
  const handleSendMessage = useCallback(async (message) => {
    if (!sessionId || !message.trim()) return

    const userMsg = { role: 'user', content: message, citations: [] }
    setMessages(prev => [...prev, userMsg])
    setChatLoading(true)

    try {
      const data = await sendChat(sessionId, message)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.answer,
        citations: data.citations,
      }])
      // Touch session in sidebar list (updated_at)
      setSessions(prev =>
        prev.map(s => s.session_id === sessionId
          ? { ...s, updated_at: new Date().toISOString() }
          : s
        ).sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at))
      )
    } catch (err) {
      if (err.message.includes('Session not found')) {
        await handleNewChat()
        return
      }
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Something went wrong. Please try again.',
        citations: [],
        isError: true,
      }])
    } finally {
      setChatLoading(false)
    }
  }, [sessionId, handleNewChat])

  const hasDocuments = uploadedFiles.length > 0 && uploadStatus === 'ready'

  return (
    <div className="app">
      <SessionSidebar
        sessions={sessions}
        activeSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewChat={handleNewChat}
        onDeleteSession={handleDeleteSession}
        loading={sessionsLoading}
      />

      <div className="app-body">
        <Header onNewSession={handleNewChat} sessionId={sessionId} />
        <main className="app-main">
          <div className="app-content">
            {!sessionId ? (
              <div className="app-welcome">
                <div className="welcome-icon">📊</div>
                <h1 className="welcome-title">Welcome to FinRAG</h1>
                <p className="welcome-sub">
                  Your AI-powered financial document assistant.
                </p>
                <button className="btn-start" onClick={handleNewChat}>
                  Start New Chat
                </button>
              </div>
            ) : (
              <>
                <UploadZone
                  onUpload={handleUpload}
                  uploadStatus={uploadStatus}
                  uploadError={uploadError}
                  uploadedFiles={uploadedFiles}
                  collapsed={hasDocuments}
                />

                {(summaryLoading || summary) && (
                  <SummaryPanel summary={summary} loading={summaryLoading} />
                )}

                {(hasDocuments || messages.length > 0) && (
                  <ChatWindow
                    messages={messages}
                    onSendMessage={handleSendMessage}
                    chatLoading={chatLoading}
                    starterQuestions={summary?.starter_questions || []}
                    hasDocuments={hasDocuments}
                  />
                )}
              </>
            )}
          </div>
        </main>
      </div>
    </div>
  )
}

