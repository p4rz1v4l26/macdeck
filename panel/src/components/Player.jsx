import { api } from '../lib/api.js'
import Icon from './Icon.jsx'

export function Artwork({ media }) {
  return (
    <div className="art" style={media?.artwork ? { backgroundImage: `url(${media.artwork})` } : undefined}>
      {!media?.artwork && <Icon name="music" />}
    </div>
  )
}

export function RoundButton({ icon, label, primary, onClick }) {
  return (
    <button className={'round' + (primary ? ' primary' : '')} onClick={onClick} aria-label={label}>
      <Icon name={icon} />
    </button>
  )
}

export function useMediaControls(refresh) {
  return async (action) => {
    try {
      await api('media/' + action, { method: 'POST' })
    } catch {
      // the next poll shows the real state either way
    }
    refresh()
  }
}
