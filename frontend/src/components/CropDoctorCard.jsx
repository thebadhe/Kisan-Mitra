import { useState } from 'react'
import { AlertCircle, Camera, CheckCircle2, Eye, Leaf, ScanSearch, ShieldAlert, X } from 'lucide-react'

const COPY = {
  mr: {
    badge: 'पीक डॉक्टर • फोटो निदान',
    cropLabel: 'ओळखलेले पीक',
    unknownCrop: 'स्पष्ट पीक आढळले नाही',
    partLabel: 'बाधित भाग',
    causesLabel: 'संभाव्य कारणे',
    symptomsLabel: 'दिसणारी लक्षणे',
    qualityTip: 'फोटो सूचना:',
    retakeHint: 'अधिक अचूक निदानासाठी दिवसाच्या प्रकाशात पानाचा जवळून स्पष्ट फोटो काढा.',
    zoomAria: 'फोटो मोठा करून पहा',
    closeAria: 'बंद करा',
    severity: {
      low: 'तीव्रता: सौम्य',
      medium: 'तीव्रता: मध्यम',
      high: 'तीव्रता: गंभीर',
      unknown: 'प्रारंभिक तपासणी',
    },
    confidence: {
      low: 'अंदाज: प्राथमिक',
      medium: 'अंदाज: मध्यम',
      high: 'अंदाज: स्पष्ट',
    },
  },
  hi: {
    badge: 'फसल डॉक्टर • फोटो जांच',
    cropLabel: 'पहचानी गई फसल',
    unknownCrop: 'स्पष्ट फसल नहीं दिखी',
    partLabel: 'प्रभावित हिस्सा',
    causesLabel: 'संभावित कारण',
    symptomsLabel: 'दिखने वाले लक्षण',
    qualityTip: 'फोटो सुझाव:',
    retakeHint: 'बेहतर जांच के लिए दिन की रोशनी में पत्ती की पास से साफ फोटो लें।',
    zoomAria: 'फोटो बड़ा करके देखें',
    closeAria: 'बंद करें',
    severity: {
      low: 'गंभीरता: कम',
      medium: 'गंभीरता: मध्यम',
      high: 'गंभीरता: अधिक',
      unknown: 'प्रारंभिक जांच',
    },
    confidence: {
      low: 'विश्वास: प्रारंभिक',
      medium: 'विश्वास: मध्यम',
      high: 'विश्वास: उच्च',
    },
  },
  en: {
    badge: 'Crop Doctor • Visual Diagnosis',
    cropLabel: 'Detected Crop',
    unknownCrop: 'No clear crop detected',
    partLabel: 'Affected Part',
    causesLabel: 'Likely Causes',
    symptomsLabel: 'Visible Symptoms',
    qualityTip: 'Photo quality note:',
    retakeHint: 'For sharper diagnosis, take a closer photo of the affected leaf in daylight.',
    zoomAria: 'View full plant photo',
    closeAria: 'Close preview',
    severity: {
      low: 'Severity: Mild',
      medium: 'Severity: Moderate',
      high: 'Severity: High',
      unknown: 'Visual Check',
    },
    confidence: {
      low: 'Confidence: Low',
      medium: 'Confidence: Medium',
      high: 'Confidence: High',
    },
  },
}

const SEVERITY_STYLES = {
  high: 'bg-light-error-container text-light-on-error-container border-light-error/30',
  medium: 'bg-light-secondary-container text-light-on-secondary-container border-light-secondary/30',
  low: 'bg-light-surface-variant text-light-primary border-light-primary/25',
  unknown: 'bg-light-surface-container text-light-on-surface-variant border-light-outline-variant/50',
}

export function buildAdvisoryShareText(answer, observation, uiLang = 'en') {
  if (!answer) return ''
  const headers = {
    mr: '🌱 *किसान मित्र — पीक सल्ला*',
    hi: '🌱 *किसान मित्र — कृषि सलाह*',
    en: '🌱 *Kisan Mitra — Crop Advisory*',
  }
  const cropPrefix = { mr: 'पीक', hi: 'फसल', en: 'Crop' }
  const causePrefix = { mr: 'संभाव्य कारण', hi: 'संभावित कारण', en: 'Likely issue' }
  const kvkLine = {
    mr: '⚠️ कृपया औषध फवारणीपूर्वी लेबल आणि जवळच्या कृषी विज्ञान केंद्राचा (KVK) सल्ला घ्या.',
    hi: '⚠️ कृपया छिड़काव से पहले उत्पाद लेबल और नजदीकी कृषि विज्ञान केंद्र (KVK) से सलाह लें।',
    en: '⚠️ Follow product label instructions and consult your nearest KVK / agriculture office.',
  }

  const lines = [headers[uiLang] || headers.en]
  if (observation?.crop) {
    lines.push(`${cropPrefix[uiLang] || cropPrefix.en}: ${observation.crop}`)
  }
  if (Array.isArray(observation?.possible_causes) && observation.possible_causes.length > 0) {
    lines.push(`${causePrefix[uiLang] || causePrefix.en}: ${observation.possible_causes.join(', ')}`)
  }
  lines.push('')
  lines.push(answer.headline)
  if (answer.explanation) {
    lines.push('')
    lines.push(answer.explanation)
  }
  if (Array.isArray(answer.steps) && answer.steps.length > 0) {
    lines.push('')
    answer.steps.forEach((st, idx) => {
      lines.push(`${idx + 1}. ${st}`)
    })
  }
  if (answer.context_note) {
    lines.push('')
    lines.push(`📌 ${answer.context_note}`)
  }
  if (answer.needs_expert) {
    lines.push('')
    lines.push(kvkLine[uiLang] || kvkLine.en)
  }
  return lines.join('\n')
}

export default function CropDoctorCard({ observation, imageUrl, lang = 'en' }) {
  const [zoomed, setZoomed] = useState(false)
  if (!observation && !imageUrl) return null

  const t = COPY[lang] || COPY.en
  const obs = observation || {}
  const sevKey = ['low', 'medium', 'high'].includes(obs.severity) ? obs.severity : 'unknown'
  const confKey = ['low', 'medium', 'high'].includes(obs.confidence) ? obs.confidence : null
  const symptoms = Array.isArray(obs.visible_symptoms) ? obs.visible_symptoms.filter(Boolean) : []
  const causes = Array.isArray(obs.possible_causes) ? obs.possible_causes.filter(Boolean) : []
  const qualityIssues = Array.isArray(obs.photo_quality_issues)
    ? obs.photo_quality_issues.filter(Boolean)
    : []

  const SevIcon =
    sevKey === 'high' ? ShieldAlert : sevKey === 'medium' ? AlertCircle : CheckCircle2

  return (
    <>
      <section className="rounded-xl bg-light-surface-container-lowest border border-light-primary/25 p-3.5 flex flex-col gap-3 shadow-xs">
        {/* Top Banner: Crop Doctor Badge + Severity & Confidence Pills */}
        <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-light-outline-variant/35">
          <div className="inline-flex items-center gap-1.5 text-light-primary font-body text-label-sm font-bold">
            <ScanSearch className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>{t.badge}</span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <span
              className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full border font-body text-xs font-semibold ${SEVERITY_STYLES[sevKey]}`}
            >
              <SevIcon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
              <span>{t.severity[sevKey]}</span>
            </span>

            {confKey && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full bg-light-surface-container-low text-light-on-surface-variant font-body text-xs">
                {t.confidence[confKey]}
              </span>
            )}
          </div>
        </div>

        {/* Middle Row: Leaf Photo Thumbnail + Crop / Part / Likely Causes */}
        <div className="flex items-start gap-3">
          {imageUrl && (
            <button
              type="button"
              aria-label={t.zoomAria}
              onClick={() => setZoomed(true)}
              className="relative group w-20 h-20 sm:w-24 sm:h-24 rounded-lg overflow-hidden border border-light-outline-variant shrink-0 bg-light-surface-container-low"
            >
              <img
                src={imageUrl}
                alt={obs.crop || t.unknownCrop}
                className="w-full h-full object-cover group-hover:scale-105 transition-transform"
              />
              <span className="absolute bottom-1 right-1 w-6 h-6 rounded-full bg-black/60 text-white grid place-items-center">
                <Eye className="w-3.5 h-3.5" aria-hidden="true" />
              </span>
            </button>
          )}

          <div className="flex flex-col gap-1.5 min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <div className="inline-flex items-center gap-1.5">
                <Leaf className="w-4 h-4 text-light-primary shrink-0" aria-hidden="true" />
                <span className="font-body text-xs text-light-on-surface-variant">
                  {t.cropLabel}:
                </span>
                <span className="font-body text-label-lg text-light-on-surface font-bold">
                  {obs.crop || t.unknownCrop}
                </span>
              </div>

              {obs.affected_part && (
                <div className="inline-flex items-center gap-1">
                  <span className="font-body text-xs text-light-on-surface-variant">
                    • {t.partLabel}:
                  </span>
                  <span className="font-body text-label-sm text-light-on-surface">
                    {obs.affected_part}
                  </span>
                </div>
              )}
            </div>

            {causes.length > 0 && (
              <div className="flex flex-col gap-1">
                <span className="font-body text-xs font-semibold text-light-on-surface-variant">
                  {t.causesLabel}:
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {causes.map((cause, i) => (
                    <span
                      key={i}
                      className="px-2.5 py-0.5 rounded-md bg-light-secondary-container/80 text-light-on-secondary-container font-body text-xs font-semibold"
                    >
                      {cause}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Observed Symptoms Chips */}
        {symptoms.length > 0 && (
          <div className="flex flex-col gap-1 pt-0.5">
            <span className="font-body text-xs font-semibold text-light-on-surface-variant">
              {t.symptomsLabel}:
            </span>
            <div className="flex flex-wrap gap-1.5">
              {symptoms.map((sym, i) => (
                <span
                  key={i}
                  className="px-2.5 py-1 rounded-full bg-light-surface-container-low border border-light-outline-variant/50 text-light-on-surface font-body text-xs"
                >
                  {sym}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Photo Quality Guidance when blurry / dark / far */}
        {qualityIssues.length > 0 && (
          <div className="rounded-md bg-light-secondary-container/50 px-3 py-2 flex items-start gap-2 font-body text-xs text-light-on-secondary-container">
            <Camera className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
            <span>
              <strong>{t.qualityTip}</strong> {qualityIssues.join(', ')} — {t.retakeHint}
            </span>
          </div>
        )}
      </section>

      {/* Lightbox Modal for Leaf Photo Inspection */}
      {zoomed && imageUrl && (
        <div
          role="dialog"
          aria-modal="true"
          onClick={() => setZoomed(false)}
          className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4"
        >
          <div
            onClick={e => e.stopPropagation()}
            className="relative max-w-2xl w-full bg-light-surface-container-lowest rounded-xl overflow-hidden shadow-xl"
          >
            <button
              type="button"
              aria-label={t.closeAria}
              onClick={() => setZoomed(false)}
              className="absolute top-3 right-3 w-10 h-10 rounded-full bg-black/65 text-white grid place-items-center hover:bg-black/85"
            >
              <X className="w-5 h-5" />
            </button>
            <img
              src={imageUrl}
              alt={obs.crop || t.unknownCrop}
              className="w-full max-h-[78vh] object-contain bg-black"
            />
            {obs.crop && (
              <div className="px-4 py-2.5 flex items-center justify-between gap-2 bg-light-surface-container-lowest">
                <span className="font-body text-label-lg text-light-on-surface font-bold">
                  {obs.crop}
                  {obs.affected_part ? ` • ${obs.affected_part}` : ''}
                </span>
                <span
                  className={`px-2.5 py-0.5 rounded-full border font-body text-xs font-semibold ${SEVERITY_STYLES[sevKey]}`}
                >
                  {t.severity[sevKey]}
                </span>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  )
}
