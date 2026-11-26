import { clockTime, dayName, startOf } from '../lib/format.js'

export function EventRow({ event, withDay }) {
  const start = startOf(event)
  return (
    <li className="event" style={event.color ? { '--event': event.color } : undefined}>
      <span className="bar" />
      <span className="when">
        {withDay && <b>{dayName(start)}</b>}
        {event.all_day ? 'All day' : clockTime(start)}
      </span>
      <span className="what">
        <b>{event.title}</b>
        {event.location && <small>{event.location}</small>}
      </span>
    </li>
  )
}

export function EventList({ events, withDay }) {
  return (
    <ul className="events">
      {events.map((e, i) => (
        <EventRow key={e.title + e.start + i} event={e} withDay={withDay} />
      ))}
    </ul>
  )
}
