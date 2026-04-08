import { useState } from 'react'
import keycloak from '../auth/keycloak.js'
import { registerUser } from '../api/client.js'
import './RegisterModal.css'

export default function RegisterModal({ onClose }) {
  const [form, setForm] = useState({
    firstName: '',
    lastName: '',
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
  })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))

  function validate() {
    const errs = {}
    if (!form.firstName.trim()) errs.firstName = 'Required'
    if (!form.lastName.trim()) errs.lastName = 'Required'
    if (form.username.trim().length < 3) errs.username = 'At least 3 characters'
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) errs.email = 'Invalid email'
    if (form.password.length < 8) errs.password = 'At least 8 characters'
    if (form.password !== form.confirmPassword) errs.confirmPassword = 'Passwords do not match'
    return errs
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setServerError(null)
    const errs = validate()
    if (Object.keys(errs).length) { setErrors(errs); return }
    setErrors({})
    setLoading(true)
    try {
      await registerUser({
        username: form.username.trim(),
        email: form.email.trim(),
        firstName: form.firstName.trim(),
        lastName: form.lastName.trim(),
        password: form.password,
      })
      setSuccess(true)
    } catch (err) {
      setServerError(err.message)
    } finally {
      setLoading(false)
    }
  }

  // Overlay click closes the modal
  function handleOverlayClick(e) {
    if (e.target === e.currentTarget) onClose()
  }

  if (success) {
    return (
      <div className="modal-overlay" onClick={handleOverlayClick}>
        <div className="modal-box">
          <div className="modal-success">
            <div className="modal-success-icon">✓</div>
            <h2 className="modal-success-title">Account created!</h2>
            <p className="modal-success-sub">Sign in with your new credentials to get started.</p>
            <button className="modal-btn-primary" onClick={() => keycloak.login()}>
              Sign In Now
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="modal-overlay" onClick={handleOverlayClick}>
      <div className="modal-box">
        <div className="modal-header">
          <h2 className="modal-title">Create your account</h2>
          <button className="modal-close" onClick={onClose} aria-label="Close">✕</button>
        </div>

        {serverError && (
          <div className="modal-error-banner">{serverError}</div>
        )}

        <form className="modal-form" onSubmit={handleSubmit} noValidate>
          <div className="modal-row">
            <div className="modal-field">
              <label className="modal-label">First name</label>
              <input
                className={`modal-input${errors.firstName ? ' invalid' : ''}`}
                value={form.firstName}
                onChange={set('firstName')}
                placeholder="Jane"
                autoComplete="given-name"
                disabled={loading}
              />
              {errors.firstName && <span className="modal-field-error">{errors.firstName}</span>}
            </div>
            <div className="modal-field">
              <label className="modal-label">Last name</label>
              <input
                className={`modal-input${errors.lastName ? ' invalid' : ''}`}
                value={form.lastName}
                onChange={set('lastName')}
                placeholder="Smith"
                autoComplete="family-name"
                disabled={loading}
              />
              {errors.lastName && <span className="modal-field-error">{errors.lastName}</span>}
            </div>
          </div>

          <div className="modal-field">
            <label className="modal-label">Username</label>
            <input
              className={`modal-input${errors.username ? ' invalid' : ''}`}
              value={form.username}
              onChange={set('username')}
              placeholder="janesmith"
              autoComplete="username"
              disabled={loading}
            />
            {errors.username && <span className="modal-field-error">{errors.username}</span>}
          </div>

          <div className="modal-field">
            <label className="modal-label">Email</label>
            <input
              className={`modal-input${errors.email ? ' invalid' : ''}`}
              type="email"
              value={form.email}
              onChange={set('email')}
              placeholder="jane@example.com"
              autoComplete="email"
              disabled={loading}
            />
            {errors.email && <span className="modal-field-error">{errors.email}</span>}
          </div>

          <div className="modal-field">
            <label className="modal-label">Password</label>
            <input
              className={`modal-input${errors.password ? ' invalid' : ''}`}
              type="password"
              value={form.password}
              onChange={set('password')}
              placeholder="Minimum 8 characters"
              autoComplete="new-password"
              disabled={loading}
            />
            {errors.password && <span className="modal-field-error">{errors.password}</span>}
          </div>

          <div className="modal-field">
            <label className="modal-label">Confirm password</label>
            <input
              className={`modal-input${errors.confirmPassword ? ' invalid' : ''}`}
              type="password"
              value={form.confirmPassword}
              onChange={set('confirmPassword')}
              placeholder="Repeat password"
              autoComplete="new-password"
              disabled={loading}
            />
            {errors.confirmPassword && <span className="modal-field-error">{errors.confirmPassword}</span>}
          </div>

          <button type="submit" className="modal-btn-primary" disabled={loading}>
            {loading ? 'Creating account…' : 'Create Account'}
          </button>
        </form>

        <p className="modal-footer-text">
          Already have an account?{' '}
          <button className="modal-link" onClick={() => keycloak.login()}>Sign in</button>
        </p>
      </div>
    </div>
  )
}
