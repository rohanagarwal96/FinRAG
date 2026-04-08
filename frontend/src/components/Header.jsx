import './Header.css'

export default function Header({ sessionId }) {
  return (
    <header className="header">
      <div className="header-inner">
        <div className="header-brand">
          <span className="header-logo">📊</span>
          <span className="header-title">FinRAG</span>
          <span className="header-subtitle">Financial Document Assistant</span>
        </div>
        {sessionId && (
          <span className="session-badge">Session active</span>
        )}
      </div>
    </header>
  )
}
