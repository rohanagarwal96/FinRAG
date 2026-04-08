/**
 * FinRAG API client
 * All calls go through Vite's proxy to http://localhost:8000
 * Authorization header is automatically injected from Keycloak.
 */
import keycloak from '../auth/keycloak.js'

const BASE = ''  // proxied by Vite

async function request(path, options = {}) {
  // Refresh the token if it expires within 30 seconds
  try {
    await keycloak.updateToken(30)
  } catch {
    keycloak.login()
    return
  }

  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${keycloak.token}`,
    },
  })

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(body.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function createSession() {
  return request('/session/create', { method: 'POST' })
}

export async function deleteSession(sessionId) {
  return request(`/session/${sessionId}`, { method: 'DELETE' })
}

export async function uploadFiles(sessionId, files) {
  const form = new FormData()
  form.append('session_id', sessionId)
  for (const file of files) {
    form.append('files', file)
  }
  return request('/upload', { method: 'POST', body: form })
}

export async function getSummary(sessionId) {
  return request(`/summary/${sessionId}`)
}

export async function sendChat(sessionId, message) {
  return request('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
  })
}

export async function listSessions() {
  return request('/sessions')
}

export async function getSessionHistory(sessionId) {
  return request(`/sessions/${sessionId}/history`)
}

export async function patchSessionTitle(sessionId, title) {
  return request(`/sessions/${sessionId}/title`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title }),
  })
}

/** Public — no auth token needed. */
export async function registerUser({ username, email, firstName, lastName, password }) {
  const res = await fetch('/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      username,
      email,
      first_name: firstName,
      last_name: lastName,
      password,
    }),
  })
  const body = await res.json().catch(() => ({ detail: res.statusText }))
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`)
  return body
}
