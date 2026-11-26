import { useEffect, useState } from 'react'
import Meter from '../components/Meter.jsx'
import { Artwork, RoundButton, useMediaControls } from '../components/Player.jsx'
import { api } from '../lib/api.js'
import { trackTime } from '../lib/format.js'
import { useNow } from '../lib/hooks.js'

export default function Music({ data, refresh }) {
  const tick = useNow(500)
  const control = useMediaControls(refresh)
  const media = data?.media
  const [volume, setVolume] = useState(null)

  useEffect(() => {
    if (media?.volume != null && volume == null) setVolume(media.volume)
  }, [media?.volume])

  if (!media) return <div className="tile message"><p className="quiet">Loading…</p></div>
  if (media.available === false) {
    return (
      <div className="tile message">
        <h2>Music</h2>
        <p>{media.hint}</p>
      </div>
    )
  }

  // the server reports position every couple of seconds; count up in between
  const elapsed = media.playing ? (tick - (data.fetchedAt || tick)) / 1000 : 0
  const position = Math.min(media.duration || 0, (media.position || 0) + elapsed)
  const changeVolume = (value) => {
    setVolume(value)
    api('volume', { method: 'POST', body: { level: value } }).catch(() => {})
  }

  return (
    <>
      <Artwork media={media} />
      <section className="player">
        <div>
          <h1>{media.title || 'Nothing playing'}</h1>
          {media.title ? (
            <>
              <div className="artist">{[media.artist, media.album].filter(Boolean).join(', ')}</div>
              {media.player && <small className="source">Playing in {media.player}</small>}
            </>
          ) : (
            <p className="hint">{media.hint}</p>
          )}
        </div>
        <div className="scrub">
          <Meter value={media.duration ? (position / media.duration) * 100 : 0} label="Track position" warn={false} />
          <div className="line">
            <small>{trackTime(position)}</small>
            <small>{trackTime(media.duration)}</small>
          </div>
        </div>
        <div className="controls">
          <RoundButton icon="previous" label="Previous track" onClick={() => control('prev')} />
          <RoundButton icon={media.playing ? 'pause' : 'play'} label={media.playing ? 'Pause' : 'Play'} primary onClick={() => control('toggle')} />
          <RoundButton icon="next" label="Next track" onClick={() => control('next')} />
        </div>
        {volume != null && (
          <label className="volume no-swipe">
            <span>Volume</span>
            <input type="range" min="0" max="100" value={volume} onChange={(e) => changeVolume(Number(e.target.value))} />
            <span>{volume}</span>
          </label>
        )}
      </section>
    </>
  )
}
