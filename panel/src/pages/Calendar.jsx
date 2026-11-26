import { EventList } from '../components/Events.jsx'
import { dayName, startOf, upcoming } from '../lib/format.js'
import { useNow } from '../lib/hooks.js'

function byDay(events) {
  const days = []
  for (const e of events) {
    const name = dayName(startOf(e))
    const last = days[days.length - 1]
    if (last && last.name === name) last.events.push(e)
    else days.push({ name, events: [e] })
  }
  return days
}

export default function Calendar({ data }) {
  useNow(60000)
  const calendar = data?.calendar
  if (!calendar) return <div className="tile message"><p className="quiet">Loading your calendar…</p></div>
  const days = byDay(upcoming(calendar.events))

  return (
    <div className="tile agenda">
      {!days.length && (
        <div className="whole">
          <h2>Nothing coming up</h2>
          <p className="quiet">Allow access to Apple Calendar, or add a Google Calendar link in Settings on your Mac.</p>
        </div>
      )}
      {days.map((d) => (
        <section key={d.name}>
          <h2>{d.name}</h2>
          <EventList events={d.events} />
        </section>
      ))}
      {calendar.notes?.map((n) => (
        <p key={n} className="quiet whole">{n}</p>
      ))}
    </div>
  )
}
