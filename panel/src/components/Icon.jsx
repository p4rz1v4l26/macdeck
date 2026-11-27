// Line icons drawn on a 24-unit grid with a 1.8 stroke. Keys can use any of these by name.
const PATHS = {
  home: 'M4 11.5 12 5l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5h-5v5H5a1 1 0 0 1-1-1z',
  music: 'M9 17.5V6.2l10-2v11.3M9 17.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Zm10-2a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Z',
  keys: 'M5 5h5v5H5zM14 5h5v5h-5zM5 14h5v5H5zM14 14h5v5h-5z',
  mac: 'M3 13h4l2.5-6 4 11 2.5-5H21',
  calendar: 'M5 6.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7.5a1 1 0 0 1 1-1ZM4 10.5h16M8 4v4M16 4v4',
  notes: 'M4.5 7l1.6 1.6L9 5.6M4.5 16l1.6 1.6L9 14.6M12.5 7.5H20M12.5 16.5H20',
  settings: 'M5 7h9M18 7h1M5 12h2M11 12h8M5 17h7M16 17h3M16 5v4M9 10v4M14 15v4',
  play: 'M8 5.5v13l11-6.5z',
  pause: 'M8 5.5v13M16 5.5v13',
  next: 'M17 6v12M5 6.5v11L14 12z',
  previous: 'M7 6v12M19 6.5v11L10 12z',
  mute: 'M4 9.5h3.5L12 6v12l-4.5-3.5H4zM16 10l4 4M20 10l-4 4',
  'volume-up': 'M4 9.5h3.5L12 6v12l-4.5-3.5H4zM15.5 9.5a3.5 3.5 0 0 1 0 5M18 7a7 7 0 0 1 0 10',
  'volume-down': 'M4 9.5h3.5L12 6v12l-4.5-3.5H4zM15.5 9.5a3.5 3.5 0 0 1 0 5',
  moon: 'M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5Z',
  camera: 'M4 8.5a1 1 0 0 1 1-1h2.5L9 5.5h6l1.5 2H19a1 1 0 0 1 1 1V18a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1zM12 16a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  windows: 'M3.5 6h7v5h-7zM13.5 6h7v5h-7zM3.5 14h7v5h-7zM13.5 14h7v5h-7z',
  launchpad: 'M6 6h.01M12 6h.01M18 6h.01M6 12h.01M12 12h.01M18 12h.01M6 18h.01M12 18h.01M18 18h.01',
  display: 'M3.5 5.5h17v11h-17zM9 20h6M12 16.5V20',
  sleep: 'M3.5 5.5h17v11h-17zM9 20h6M12 16.5V20M10 9h4l-4 4h4',
  link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  command: 'M9 9V6.5A2.5 2.5 0 1 0 6.5 9H9zm0 0h6m-6 0v6m6-6V6.5A2.5 2.5 0 1 1 17.5 9H15zm0 0v6m0 0h-6m6 0h2.5a2.5 2.5 0 1 1-2.5 2.5V15zm-6 0H6.5A2.5 2.5 0 1 0 9 17.5V15z',
  terminal: 'M4 5.5h16v13H4zM7.5 10l2.5 2-2.5 2M12 14.5h4',
  steps: 'M5 6h14M5 12h10M5 18h6',
  folder: 'M3.5 7a1 1 0 0 1 1-1h4.5l2 2h8.5a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1z',
  back: 'M14.5 6 8.5 12l6 6',
  app: 'M6.5 4h11A2.5 2.5 0 0 1 20 6.5v11a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 17.5v-11A2.5 2.5 0 0 1 6.5 4z',
  close: 'M6.5 6.5l11 11M17.5 6.5l-11 11',
  up: 'M12 19V5M6 11l6-6 6 6',
  down: 'M12 5v14M6 13l6 6 6-6',
  info: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 11v5.5M12 7.5h.01',
  warning: 'M12 4 2.8 19.5h18.4zM12 10v4.5M12 17h.01',
  bell: 'M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5zM10 20.5h4',
  globe: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9s1-6.5 3.5-9z',
  code: 'M9 7l-5 5 5 5M15 7l5 5-5 5',
  mail: 'M3.5 6h17v12h-17zM3.5 7l8.5 6 8.5-6',
  lock: 'M6.5 11h11v9h-11zM9 11V8a3 3 0 0 1 6 0v3',
  star: 'M12 4l2.5 5.3 5.7.7-4.2 3.9 1.1 5.6L12 16.8l-5.1 2.7 1.1-5.6-4.2-3.9 5.7-.7z',
  bolt: 'M13 3 5 13.5h6L10 21l8-10.5h-6z',
  laptop: 'M5.5 6h13a1 1 0 0 1 1 1v8.5h-15V7a1 1 0 0 1 1-1zM2.5 18.5h19',
  keyboard: 'M3.5 7h17v10h-17zM7 10.5h.01M10 10.5h.01M13 10.5h.01M16.5 10.5h.01M8 14h8',
  mouse: 'M12 3.5a5.5 5.5 0 0 1 5.5 5.5v6a5.5 5.5 0 0 1-11 0V9A5.5 5.5 0 0 1 12 3.5zM12 7v3',
  trackpad: 'M5 5.5h14a.5.5 0 0 1 .5.5v12a.5.5 0 0 1-.5.5H5a.5.5 0 0 1-.5-.5V6a.5.5 0 0 1 .5-.5zM4.5 14.5h15M12 14.5v4',
  headphones: 'M4 15.5V12a8 8 0 0 1 16 0v3.5M4 15h3v5H5a1 1 0 0 1-1-1zM20 15h-3v5h2a1 1 0 0 0 1-1z',
  phone: 'M8 3.5h8a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1zM11 17.5h2',
  tablet: 'M5.5 3.5h13a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1h-13a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1zM11 17.5h2',
  gamepad: 'M7.5 8h9A4.5 4.5 0 0 1 21 12.5v1a2.8 2.8 0 0 1-5 1.7L14.8 14H9.2L8 15.2a2.8 2.8 0 0 1-5-1.7v-1A4.5 4.5 0 0 1 7.5 8zM8 10.5v3M6.5 12h3M15.5 11h.01M17.5 13h.01',
  device: 'M3.5 8h15v8h-15zM20.5 10.5v3',
}

const FILLED = new Set(['play', 'next', 'previous'])

export const ICON_NAMES = Object.keys(PATHS)
export const hasIcon = (name) => Object.prototype.hasOwnProperty.call(PATHS, name)

export default function Icon({ name, className = '' }) {
  if (!hasIcon(name)) return null
  return (
    <svg
      className={'icon ' + className}
      viewBox="0 0 24 24"
      fill={FILLED.has(name) ? 'currentColor' : 'none'}
      stroke="currentColor"
      strokeWidth={name === 'launchpad' ? 3.2 : 1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={PATHS[name]} />
    </svg>
  )
}
