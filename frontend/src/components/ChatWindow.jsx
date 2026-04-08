import { useEffect, useRef, useState } from 'react'
import ChatMessage from './ChatMessage.jsx'
import './ChatWindow.css'

export default function ChatWindow({
  messages,
  onSendMessage,
  chatLoading,
  starterQuestions,
}) {
  const [input, setInput] = useState('')
  const [starterUsed, setStarterUsed] = useState(false)
  const bottomRef = useRef(null)
  const textareaRef = useRef(null)

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, chatLoading])

  const handleSubmit = (e) => {
    e?.preventDefault()
    const msg = input.trim()
    if (!msg || chatLoading) return
    setInput('')
    onSendMessage(msg)
  }

  const handleStarterClick = (question) => {
    setStarterUsed(true)
    onSendMessage(question)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const showStarters = !starterUsed && starterQuestions.length > 0 && messages.length === 0

  return (
    <div className="chat-window">
      {showStarters && (
        <div className="starter-questions">
          <p className="starter-label">Suggested questions</p>
          <div className="starter-chips">
            {starterQuestions.map((q, i) => (
              <button
                key={i}
                className="starter-chip"
                onClick={() => handleStarterClick(q)}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="chat-messages">
        {messages.length === 0 && !showStarters && (
          <div className="chat-empty">
            Ask a question about your uploaded documents.
          </div>
        )}

        {messages.map((msg, i) => (
          <ChatMessage key={i} message={msg} />
        ))}

        {chatLoading && (
          <div className="chat-typing">
            <span />
            <span />
            <span />
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      <form className="chat-input-area" onSubmit={handleSubmit}>
        <textarea
          ref={textareaRef}
          className="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your documents…"
          rows={1}
          disabled={chatLoading}
          aria-label="Chat message"
        />
        <button
          type="submit"
          className="chat-send-btn"
          disabled={!input.trim() || chatLoading}
          aria-label="Send message"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <line x1="22" y1="2" x2="11" y2="13" />
            <polygon points="22 2 15 22 11 13 2 9 22 2" />
          </svg>
        </button>
      </form>
    </div>
  )
}
