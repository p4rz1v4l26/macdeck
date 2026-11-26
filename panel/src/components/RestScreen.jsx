import { useState } from 'react'
import { clockTime } from '../lib/format.js'
import { useNow } from '../lib/hooks.js'

// Goes dark when the Mac has been idle for a while (and nothing is playing), showing a dim
// clock that changes place every few minutes so no pixel stays lit. A tap wakes it for a minute.
export default function RestScreen({ data }) {
  const now = useNow(20000)
  const [awakeUntil, setAwakeUntil] = useState(0)
  const minutes = data?.rest_minutes || 0
  const resting = minutes > 0 && (data?.idle || 0) >= minutes * 60 && !data?.media?.playing && now > awakeUntil
  if (!resting) return null
  const date = new Date(now)
  const spot = date.getMinutes() % 6
  return (
    <button className="rest" onClick={() => setAwakeUntil(Date.now() + 60000)} aria-label="Wake the panel">
      <span style={{ left: 8 + (spot % 3) * 30 + '%', top: 12 + Math.floor(spot / 3) * 45 + '%' }}>{clockTime(date)}</span>
    </button>
  )
}
