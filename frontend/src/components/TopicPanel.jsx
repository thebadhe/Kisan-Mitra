import { CloudSun, Droplets, FlaskConical, Leaf, MessageCircle, Sprout, TrendingUp } from 'lucide-react'

const topicIcons = [Leaf, CloudSun, TrendingUp, Droplets, FlaskConical, Sprout]

export default function TopicPanel({ labels, disabled, onAsk }) {
  return (
    <aside className="space-y-5">
      <section className="panel topic-panel" aria-labelledby="topics">
        <h2 id="topics">{labels.topics}</h2>
        <p className="muted">{labels.topicHint}</p>
        <div className="topic-grid grid grid-cols-2 gap-3">
          {labels.categories.map((name, index) => {
            const Icon = topicIcons[index]
            return (
              <button key={index} className="topic" type="button" disabled={disabled}
                onClick={() => onAsk(labels.categoryPrompts[index])}>
                <span className={`topic-icon tone-${index}`}><Icon size={21} strokeWidth={1.9} /></span>
                <span>{name}</span>
              </button>
            )
          })}
        </div>
      </section>
      <section className="panel samples-panel" aria-labelledby="samples">
        <h2 id="samples">{labels.samples}</h2>
        <ul>
          {labels.questions.map(question => (
            <li key={question}>
              <button type="button" className="sample" disabled={disabled} onClick={() => onAsk(question)}>
                <span>{question}</span>
                <MessageCircle size={17} className="shrink-0" aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      </section>
    </aside>
  )
}
