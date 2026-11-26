export default function StartScreen({ onStart }) {
  return (
    <button className="start" onClick={onStart} autoFocus>
      <b>MacDeck</b>
      <span>Tap anywhere to start</span>
    </button>
  )
}
