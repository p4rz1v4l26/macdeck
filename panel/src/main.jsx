import '@fontsource-variable/inter'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './styles/tokens.css'
import './styles/base.css'
import './styles/app.css'

// Only on a secure page (the Mac itself, or a phone on USB), which is also where Chrome allows installing.
if ('serviceWorker' in navigator && window.isSecureContext && import.meta.env.MODE !== 'demo') {
  navigator.serviceWorker.register('sw.js').catch(() => {})
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
