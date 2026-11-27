import { demoApi } from './demo.js'

// Talks to the MacDeck server. A phone on Wi-Fi sends the pairing key with every request;
// the Mac itself and a phone on USB don't need one.

export const local = {
  get(name, fallback) {
    try {
      return localStorage.getItem('macdeck.' + name) ?? fallback
    } catch {
      return fallback
    }
  },
  set(name, value) {
    try {
      localStorage.setItem('macdeck.' + name, value)
    } catch {
      // private mode or storage blocked: settings just won't persist on this device
    }
  },
}

// Opening the pairing link (…/?key=…) stores the key on this phone, then tidies the address bar.
const params = new URLSearchParams(location.search)
if (params.get('key')) {
  local.set('key', params.get('key'))
  history.replaceState(null, '', location.pathname + location.hash)
}

function pairingKey() {
  return local.get('key', '')
}

export const DEMO = import.meta.env.MODE === 'demo'

export async function api(path, options = {}) {
  if (DEMO) return demoApi(path, options)
  const { method = 'GET', body } = options
  const res = await fetch('/api/' + path, {
    method,
    headers: { 'X-Key': pairingKey(), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}))
    const error = new Error(detail.error || detail.detail || 'Request failed')
    error.status = res.status
    throw error
  }
  return res.json()
}

export function iconUrl(keyId) {
  return `/api/icon/${encodeURIComponent(keyId)}?k=${encodeURIComponent(pairingKey())}`
}
