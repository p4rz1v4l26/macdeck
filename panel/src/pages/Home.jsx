import BatteryRings from '../components/BatteryRings.jsx'
import ClaudeUsage from '../components/ClaudeUsage.jsx'
import { EventList } from '../components/Events.jsx'
import { Artwork, RoundButton, useMediaControls } from '../components/Player.jsx'
import { upcoming } from '../lib/format.js'
import { useNow } from '../lib/hooks.js'

function calendarLine(calendar) {
  if (!calendar) return 'Loading your calendar…'
  if (calendar.notes?.length) return calendar.notes[0]
  return 'Nothing on the calendar this week.'
}

export default function Home({ data, go, refresh }) {
  const now = new Date(useNow())
  const control = useMediaControls(refresh)
  const media = data?.media
  const next = upcoming(data?.calendar?.events).slice(0, 2)
  const [time, period] = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }).split(/\s/)

  return (
    <>
      <section className="clock">
        <div className="time">
          {time}
          {period && <span>{period}</span>}
        </div>
        <div className="date">{now.toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long' })}</div>
        <BatteryRings devices={data?.batteries} limit={4} />
      </section>
      <section className="stack">
        <button className="tile" onClick={() => go('calendar')}>
          <h2>Up next</h2>
          {next.length ? <EventList events={next} withDay /> : <p className="quiet">{calendarLine(data?.calendar)}</p>}
        </button>
        <div className="tile mini-player">
          <Artwork media={media} />
          <button className="meta" onClick={() => go('music')}>
            <b>{media?.title || 'Nothing playing'}</b>
            <small>{media?.title ? media.artist : media?.hint ? 'Tap for setup help' : 'Play something on your Mac'}</small>
          </button>
          <RoundButton icon={media?.playing ? 'pause' : 'play'} label={media?.playing ? 'Pause' : 'Play'} onClick={() => control('toggle')} />
          <RoundButton icon="next" label="Next track" onClick={() => control('next')} />
        </div>
        <div className="tile">
          <h2>Claude</h2>
          <ClaudeUsage usage={data?.claude} sideBySide />
        </div>
      </section>
    </>
  )
}
