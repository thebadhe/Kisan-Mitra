import {
  AlertTriangle,
  Bell,
  CheckCircle2,
  CloudRain,
  CloudSun,
  Droplets,
  MapPin,
  ShieldAlert,
} from 'lucide-react'
import { formatLocalDate } from '../locales/liveVoice.js'

const COPY = {
  mr: {
    title: 'स्थानिक शेती माहिती',
    sub: 'आजचे हवामान, फवारणी सल्ला व आठवणी',
    weatherLabel: 'आजचे हवामान',
    loading: 'हवामान तपासत आहे...',
    unavailable: 'थेट माहिती सध्या उपलब्ध नाही.',
    noLoc: 'तुमच्या गावाचे हवामान पाहण्यासाठी ठिकाण जोडा.',
    setLocBtn: 'ठिकाण निवडा',
    highLow: (hi, lo) => `कमाल ${hi}° • किमान ${lo}°`,
    humidity: h => `आर्द्रता ${h}%`,
    rainToday: p => `पावसाची शक्यता ${p}%`,
    rainAlert: p => `पुढील ३ दिवसांत पावसाची शक्यता ${p}%`,
    advisoryLabel: 'शेतीकाम सल्ला:',
    avoidSpray: p =>
      p != null
        ? `आज औषध फवारणी टाळा — पावसाची शक्यता ${p}% आहे.`
        : 'आज औषध फवारणी टाळा — सध्या पाऊस सुरू आहे.',
    rainTomorrow: p => `उद्या ${p}% पावसाची शक्यता — काढणी व कोरडी कामे आजच पूर्ण करा.`,
    fungalWatch: h => `जास्त आर्द्रता (${h}%) — बुरशी व तांबेरा रोगासाठी खालची पाने तपासा.`,
    heatWatch: hi => `जास्त तापमान (${hi}°C) — पाणी व फवारणी सकाळी लवकर किंवा संध्याकाळीच करा.`,
    goodWindow: 'कोरडे व अनुकूल हवामान — आज फवारणी, खुरपणी व शेतीकामासाठी योग्य वेळ.',
    remindersLabel: 'आठवणी',
    duePrefix: 'देय:',
  },
  hi: {
    title: 'स्थानीय खेती जानकारी',
    sub: 'आज का मौसम, छिड़काव सलाह और रिमाइंडर',
    weatherLabel: 'आज का मौसम',
    loading: 'मौसम की जानकारी ला रहे हैं...',
    unavailable: 'लाइव जानकारी अभी उपलब्ध नहीं है।',
    noLoc: 'अपने इलाके का मौसम देखने के लिए स्थान जोड़ें।',
    setLocBtn: 'स्थान जोड़ें',
    highLow: (hi, lo) => `अधिकतम ${hi}° • न्यूनतम ${lo}°`,
    humidity: h => `नमी ${h}%`,
    rainToday: p => `बारिश की संभावना ${p}%`,
    rainAlert: p => `अगले 3 दिनों में ${p}% बारिश की संभावना`,
    advisoryLabel: 'खेत कार्य सलाह:',
    avoidSpray: p =>
      p != null
        ? `आज दवा का छिड़काव टालें — ${p}% बारिश की संभावना है।`
        : 'आज छिड़काव टालें — बारिश हो रही है।',
    rainTomorrow: p => `कल ${p}% बारिश की संभावना — कटाई और सूखे काम आज पूरे करें।`,
    fungalWatch: h => `अधिक नमी (${h}%) — फफूंद/रतुआ रोग के लिए निचली पत्तियां जांचें।`,
    heatWatch: hi => `तेज गर्मी (${hi}°C) — सिंचाई या छिड़काव सुबह जल्दी या शाम को ही करें।`,
    goodWindow: 'सूखा व अनुकूल मौसम — आज छिड़काव, निराई और खेत के काम के लिए सही समय।',
    remindersLabel: 'रिमाइंडर',
    duePrefix: 'तारीख:',
  },
  en: {
    title: 'Local Farm Update',
    sub: "Today's weather, spray window & reminders",
    weatherLabel: "Today's Weather",
    loading: 'Checking local weather...',
    unavailable: 'Live weather is unavailable right now.',
    noLoc: 'Add your village or state to see local weather.',
    setLocBtn: 'Set location',
    highLow: (hi, lo) => `High ${hi}° • Low ${lo}°`,
    humidity: h => `Humidity ${h}%`,
    rainToday: p => `Rain ${p}%`,
    rainAlert: p => `${p}% chance of rain in next 3 days`,
    advisoryLabel: 'Field Advisory:',
    avoidSpray: p =>
      p != null
        ? `Hold pesticide/foliar spray today — ${p}% rain risk.`
        : 'Hold spraying today — active precipitation reported.',
    rainTomorrow: p => `${p}% rain chance tomorrow — finish harvesting or dry field work today.`,
    fungalWatch: h => `High humidity (${h}%) — elevated fungal/rust risk; scout lower leaves.`,
    heatWatch: hi => `High heat (${hi}°C) — irrigate or spray only in early morning or evening.`,
    goodWindow: 'Favorable dry window today for spraying, weeding & field work.',
    remindersLabel: 'Reminders',
    duePrefix: 'Due:',
  },
}

export function computeFieldAdvisory({ precipitation, todayRain, tomorrowRain, humidity, hi }, t) {
  if ((typeof precipitation === 'number' && precipitation > 0.2) || (typeof todayRain === 'number' && todayRain >= 50)) {
    return {
      tone: 'avoid',
      text: t.avoidSpray(typeof todayRain === 'number' && todayRain >= 50 ? Math.round(todayRain) : null),
    }
  }
  if (typeof tomorrowRain === 'number' && tomorrowRain >= 60) {
    return { tone: 'caution', text: t.rainTomorrow(Math.round(tomorrowRain)) }
  }
  if (typeof humidity === 'number' && humidity >= 80) {
    return { tone: 'caution', text: t.fungalWatch(Math.round(humidity)) }
  }
  if (typeof hi === 'number' && hi >= 36) {
    return { tone: 'caution', text: t.heatWatch(Math.round(hi)) }
  }
  return { tone: 'good', text: t.goodWindow }
}

export default function WeatherSummaryCard({
  lang,
  dashboard,
  loading = false,
  onOpenProfile,
  onToggleReminder,
}) {
  const t = COPY[lang] || COPY.en
  const weatherEnv = dashboard?.weather
  const isNoLocation = weatherEnv?.error === 'no_location'
  const hasWeatherError = Boolean(weatherEnv?.error && !isNoLocation)
  const w = weatherEnv?.data || (!weatherEnv?.error ? weatherEnv : null)
  const cur = w?.current || {}
  const days = Array.isArray(w?.days) ? w.days : []
  const today = days[0] || {}
  const tomorrow = days[1] || {}
  const temp =
    cur.temperature_2m ?? cur.temperature_c ?? cur.temp_c ?? today.maximum ?? today.temp_max_c
  const hi = today.maximum ?? today.temp_max_c
  const lo = today.minimum ?? today.temp_min_c
  const humidity = cur.relative_humidity_2m
  const precipitation = cur.precipitation
  const todayRain = today.rain_probability
  const tomorrowRain = tomorrow.rain_probability
  const max3DayRain = days.reduce(
    (acc, d) => (typeof d?.rain_probability === 'number' ? Math.max(acc, d.rain_probability) : acc),
    0,
  )
  const reminders = Array.isArray(dashboard?.reminders) ? dashboard.reminders : []

  const advisory =
    w && !hasWeatherError
      ? computeFieldAdvisory({ precipitation, todayRain, tomorrowRain, humidity, hi }, t)
      : null

  const advisoryStyle =
    advisory?.tone === 'avoid'
      ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
      : advisory?.tone === 'caution'
        ? 'bg-light-secondary-container text-light-on-secondary-container border-light-secondary/30'
        : 'bg-light-surface-variant/80 text-light-primary border-light-primary/25'

  const AdvisoryIcon =
    advisory?.tone === 'avoid'
      ? ShieldAlert
      : advisory?.tone === 'caution'
        ? AlertTriangle
        : CheckCircle2

  return (
    <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-md shadow-sm border border-light-outline-variant/30 flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
            {t.title}
          </h2>
          <p className="font-body text-xs sm:text-label-sm text-light-on-surface-variant">{t.sub}</p>
        </div>
        {w?.place && (
          <button
            type="button"
            onClick={onOpenProfile}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-light-surface-container-low hover:bg-light-surface-variant text-light-primary font-body text-xs font-semibold max-w-[165px]"
          >
            <MapPin className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
            <span className="truncate">{w.place}</span>
          </button>
        )}
      </div>

      {!dashboard && loading ? (
        <p className="font-body text-body-md text-light-on-surface-variant">{t.loading}</p>
      ) : isNoLocation ? (
        <div className="bg-light-surface-container-low rounded-md p-3.5 flex flex-wrap items-center justify-between gap-2.5">
          <span className="font-body text-body-md text-light-on-surface-variant">{t.noLoc}</span>
          {onOpenProfile && (
            <button
              type="button"
              onClick={onOpenProfile}
              className="inline-flex items-center gap-1.5 min-h-10 px-3.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-sm"
            >
              <MapPin className="w-4 h-4" aria-hidden="true" />
              <span>{t.setLocBtn}</span>
            </button>
          )}
        </div>
      ) : !w || hasWeatherError ? (
        <p className="font-body text-body-md text-light-on-surface-variant">{t.unavailable}</p>
      ) : (
        <div className="bg-light-surface-container-low rounded-md p-3.5 flex flex-col gap-2.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <CloudSun className="w-6 h-6 text-light-primary shrink-0" aria-hidden="true" />
              <div className="flex flex-col">
                <span className="font-body text-xs font-semibold text-light-on-surface-variant">
                  {t.weatherLabel}
                </span>
                <span className="font-body text-headline-md text-light-on-surface leading-tight">
                  {temp != null ? `${Math.round(temp * 10) / 10}°C` : '—'}
                </span>
              </div>
            </div>
            {hi != null && lo != null && (
              <span className="font-body text-label-sm text-light-on-surface-variant text-right">
                {t.highLow(Math.round(hi), Math.round(lo))}
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs font-body text-light-on-surface-variant">
            {humidity != null && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-light-surface-container-lowest">
                <Droplets className="w-3.5 h-3.5 text-light-primary" aria-hidden="true" />
                <span>{t.humidity(Math.round(humidity))}</span>
              </span>
            )}
            {todayRain != null && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-light-surface-container-lowest">
                <CloudRain className="w-3.5 h-3.5 text-light-primary" aria-hidden="true" />
                <span>{t.rainToday(Math.round(todayRain))}</span>
              </span>
            )}
            {max3DayRain >= 40 && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-semibold">
                <CloudRain className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span>{t.rainAlert(Math.round(max3DayRain))}</span>
              </span>
            )}
          </div>

          {/* Deterministic Field Spray & Work Decision Badge */}
          {advisory && (
            <div
              className={`rounded-md border px-3 py-2 flex items-start gap-2 font-body text-xs leading-snug ${advisoryStyle}`}
            >
              <AdvisoryIcon className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
              <span>
                <strong className="font-semibold">{t.advisoryLabel}</strong> {advisory.text}
              </span>
            </div>
          )}
        </div>
      )}

      {reminders.length > 0 && (
        <div className="flex flex-col gap-2 pt-1">
          <div className="flex items-center gap-1.5 text-light-on-surface">
            <Bell className="w-4 h-4 text-light-primary" aria-hidden="true" />
            <span className="font-body text-label-lg">{t.remindersLabel}</span>
          </div>
          {reminders.map(rem => (
            <label
              key={rem.id}
              className="flex items-start gap-2.5 p-2.5 rounded-md bg-light-surface-container-low cursor-pointer"
            >
              {onToggleReminder && (
                <input
                  id={`reminder-chk-${rem.id}`}
                  name={`reminder-${rem.id}`}
                  type="checkbox"
                  checked={Boolean(rem.done)}
                  onChange={() => onToggleReminder(rem)}
                  className="mt-1 w-5 h-5 accent-light-primary shrink-0"
                />
              )}
              <div className="flex flex-col">
                <span
                  className={`font-body text-body-md ${
                    rem.done ? 'line-through text-light-on-surface-variant' : 'text-light-on-surface'
                  }`}
                >
                  {rem.text}
                </span>
                <span className="font-body text-label-sm text-light-on-surface-variant">
                  {t.duePrefix} {formatLocalDate(rem.due_date, lang)}
                </span>
              </div>
            </label>
          ))}
        </div>
      )}
    </article>
  )
}
