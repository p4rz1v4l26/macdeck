import { useEffect, useRef, useState } from 'react'
import { api } from '../lib/api.js'

export default function Notes({ data, refresh }) {
  const notes = data?.notes
  const [text, setText] = useState(null)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const typing = useRef(false)
  const timer = useRef(null)

  useEffect(() => {
    if (notes && !typing.current) setText(notes.text)
  }, [notes?.text])

  if (!notes) return <div className="tile message"><p className="quiet">Loading your notes…</p></div>

  const send = async (path, body, method = 'POST') => {
    setBusy(true)
    try {
      await api(path, { method, body })
    } catch {
      // shown as unchanged on the next poll
    }
    await refresh()
    setBusy(false)
  }

  const add = (e) => {
    e.preventDefault()
    if (!draft.trim()) return
    send('todos', { title: draft.trim() })
    setDraft('')
  }

  // save a moment after typing stops
  const write = (value) => {
    setText(value)
    typing.current = true
    clearTimeout(timer.current)
    timer.current = setTimeout(async () => {
      await api('note', { method: 'PUT', body: { text: value } }).catch(() => {})
      typing.current = false
    }, 700)
  }

  const fromReminders = notes.source === 'reminders'
  return (
    <>
      <div className="tile todos no-swipe">
        <div className="line">
          <h2>{fromReminders ? 'Reminders' : 'To-dos'}</h2>
          {!fromReminders && notes.todos.some((t) => t.done) && (
            <button className="link" onClick={() => send('todos/clear')}>Clear done</button>
          )}
        </div>
        <ul>
          {notes.todos.map((t) => (
            <li key={t.id}>
              <button className="todo" role="checkbox" aria-checked={t.done} disabled={busy} onClick={() => send('todos/toggle', { id: t.id })}>
                <i aria-hidden="true" />
                <span>{t.title}</span>
              </button>
            </li>
          ))}
          {!notes.todos.length && <li className="quiet">{notes.hint || 'Nothing to do. Add something below.'}</li>}
        </ul>
        <form onSubmit={add}>
          <input value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Add a to-do" aria-label="New to-do" />
          <button className="btn" type="submit">Add</button>
        </form>
      </div>
      <div className="tile note no-swipe">
        <h2>Note</h2>
        <textarea value={text ?? ''} onChange={(e) => write(e.target.value)} placeholder="Jot something down. It saves as you type." aria-label="Note" />
      </div>
    </>
  )
}
