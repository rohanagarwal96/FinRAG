import { useState } from 'react'
import keycloak from '../auth/keycloak.js'
import RegisterModal from './RegisterModal.jsx'
import './LandingPage.css'

export default function LandingPage({ keycloakDown = false }) {
  const [showRegister, setShowRegister] = useState(false)
  return (
    <div className="landing">
      {showRegister && <RegisterModal onClose={() => setShowRegister(false)} />}
      {keycloakDown && (
        <div className="landing-alert">
          Authentication service is unavailable. Run{' '}
          <code>docker compose up -d</code> to start Keycloak.
        </div>
      )}
      {/* Nav */}
      <nav className="landing-nav">
        <div className="landing-nav-inner">
          <div className="landing-brand">
            <span className="landing-logo">📊</span>
            <span className="landing-brand-name">FinRAG</span>
          </div>
          <button className="btn-signin-nav" onClick={() => keycloak.login()}>
            Sign In
          </button>
        </div>
      </nav>

      {/* Hero */}
      <section className="landing-hero">
        <div className="landing-hero-inner">
          <div className="landing-badge">AI-Powered Financial Intelligence</div>
          <h1 className="landing-headline">
            Ask anything about your<br />
            <span className="landing-headline-accent">financial documents</span>
          </h1>
          <p className="landing-subheadline">
            Upload annual reports, earnings calls, or filings and get instant,
            cited answers — powered by retrieval-augmented generation.
          </p>
          <div className="landing-cta">
            <button className="btn-cta-primary" onClick={() => keycloak.login()}>
              Get Started Free
            </button>
            <button className="btn-cta-secondary" onClick={() => setShowRegister(true)}>
              Create Account
            </button>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="landing-features">
        <div className="landing-features-inner">
          <div className="feature-card">
            <div className="feature-icon">📄</div>
            <h3 className="feature-title">Multi-Document Analysis</h3>
            <p className="feature-desc">
              Upload PDFs, Word docs, and text files. FinRAG parses and indexes
              them all for unified search.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">💬</div>
            <h3 className="feature-title">Cited Answers</h3>
            <p className="feature-desc">
              Every answer comes with source citations showing exactly which
              document and page the information came from.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">🕑</div>
            <h3 className="feature-title">Persistent Sessions</h3>
            <p className="feature-desc">
              Your chats and document sessions are saved. Pick up any
              conversation right where you left off.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="landing-footer">
        <span>© {new Date().getFullYear()} FinRAG · Financial Document Assistant</span>
      </footer>
    </div>
  )
}
