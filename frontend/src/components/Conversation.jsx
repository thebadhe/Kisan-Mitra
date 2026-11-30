import { Square, Volume2 } from 'lucide-react'
import { languages } from '../locales/content.js'

export default function Conversation({ turns, pending, labels, ai, canPlay, speaking, onPlay, onStop }) {
  if (!turns.length && !pending) return null
  return (
    <div className="conversation" role="log" aria-live="polite" aria-label={labels.assistant}>
      {turns.map((turn, index) => (
        <article key={turn.id}>
          <p className="turn-label">{labels.you}</p>
          <p className="question" lang={turn.language}>{turn.question}</p>
          <div className="answer">
            <p className="turn-label">{labels.answer}</p>
            {ai && turn.response_provider !== 'insufficient_evidence' && (
              <p className="answer-provider">{turn.response_provider === 'qwen_grounded' ? labels.qwenAnswer : labels.rulesAnswer}</p>
            )}
            <p lang={turn.language}>{turn.answer}</p>
            {turn.sources.length > 0 && (
              <ul className="sources" aria-label={labels.sources}>
                {turn.sources.map(({ label, url }) => (
                  <li key={url}><a href={url} lang="en" target="_blank" rel="noreferrer">{label}</a></li>
                ))}
              </ul>
            )}
            <div className="flex flex-wrap gap-2">
              <button className="audio-button" type="button" disabled={!canPlay}
                onClick={() => onPlay(turn.answer, languages.find(item => item.code === turn.language).locale)}>
                <Volume2 size={17} aria-hidden="true" /> {labels.repeat}
              </button>
              {index === turns.length - 1 && (
                <button className="audio-button" type="button" disabled={!speaking} onClick={onStop}>
                  <Square size={14} aria-hidden="true" /> {labels.stop}
                </button>
              )}
            </div>
          </div>
        </article>
      ))}
      {pending && (
        <div>
          <p className="turn-label">{labels.you}</p>
          <p className="question" lang={pending.language}>{pending.question}</p>
        </div>
      )}
    </div>
  )
}
