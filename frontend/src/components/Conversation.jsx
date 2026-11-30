import { Square, Volume2 } from 'lucide-react'
import { languages } from '../locales/content.js'

function LiveDetails({ data, language, labels }) {
  const locale = languages.find(item => item.code === language).locale
  const date = data.data_date && new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: 'UTC' })
    .format(new Date(`${data.data_date}T00:00:00Z`))
  const time = data.retrieved_at && new Intl.DateTimeFormat(locale, {
    dateStyle: 'medium', timeStyle: 'short', timeZone: data.timezone || 'Asia/Kolkata',
  }).format(new Date(data.retrieved_at))
  return (
    <div className="answer-provider">
      <p>{labels.tools[data.tool]} · {labels[data.freshness]}</p>
      <ul className="tool-details">
        {date && <li>{labels.dataDate} <time dateTime={data.data_date}>{date}</time></li>}
        {time && <li>{labels.retrieved} <time dateTime={data.retrieved_at}>{time}</time></li>}
        {data.timezone && <li>{labels.zone} {data.timezone}</li>}
      </ul>
    </div>
  )
}

export default function Conversation({ turns, pending, labels, canPlay, speaking, onPlay, onStop }) {
  if (!turns.length && !pending) return null
  const providerLabels = {
    knowledge_rules: labels.rulesAnswer,
    qwen_grounded: labels.qwenAnswer,
    qwen_general: labels.generalAnswer,
  }
  return (
    <div className="conversation" role="log" aria-live="polite" aria-label={labels.assistant}>
      {turns.map((turn, index) => (
        <article key={turn.id}>
          <p className="turn-label">{labels.you}</p>
          <p className="question" lang={turn.language}>{turn.question}</p>
          <div className="answer">
            <p className="turn-label">{labels.answer}</p>
            {turn.external_data ? <LiveDetails data={turn.external_data} language={turn.language} labels={labels.live} />
              : providerLabels[turn.response_provider] && (
              <p className="answer-provider">{providerLabels[turn.response_provider]}</p>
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
