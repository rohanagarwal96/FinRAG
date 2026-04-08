import './ChatMessage.css'

export default function ChatMessage({ message }) {
  const isUser = message.role === 'user'

  return (
    <div className={`chat-message ${isUser ? 'user' : 'assistant'}${message.isError ? ' error' : ''}`}>
      <div className="chat-bubble">
        <p className="chat-content">{message.content}</p>

        {!isUser && message.citations && message.citations.length > 0 && (
          <div className="chat-citations">
            <span className="citations-label">Sources:</span>
            {message.citations.map((c, i) => (
              <span key={i} className="citation-pill">
                {c.filename}, p.&nbsp;{c.page_number}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
