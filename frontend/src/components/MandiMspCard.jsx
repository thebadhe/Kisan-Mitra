import { ArrowDownRight, ArrowUpRight, Landmark, Minus, TrendingUp } from 'lucide-react'
import { formatLocalDate } from '../locales/liveVoice.js'

const COPY = {
  mr: {
    badge: 'बाजारभाव व शासकीय हमीभाव (MSP)',
    modalLabel: 'मंडी सरासरी (मॉडल) दर',
    mspLabel: 'शासकीय हमीभाव (MSP)',
    perQtl: '/ क्विंटल',
    staleTag: 'मागील नोंद',
    aboveMsp: (diff, pct) => `हमीभावापेक्षा ₹${diff} जास्त (+${pct}%)`,
    belowMsp: diff => `हमीभावापेक्षा ₹${Math.abs(diff)} कमी — शासकीय खरेदी केंद्र / e-NAM तपासा`,
    atMsp: 'शासकीय हमीभावाच्या आसपास दर',
    marketCol: 'बाजार समिती',
    rangeCol: 'किमान–कमाल',
    modalCol: 'मॉडल दर',
  },
  hi: {
    badge: 'मंडी भाव बनाम सरकारी MSP',
    modalLabel: 'मंडी मॉडल भाव',
    mspLabel: 'सरकारी समर्थन मूल्य (MSP)',
    perQtl: '/ क्विंटल',
    staleTag: 'पिछला रिकॉर्ड',
    aboveMsp: (diff, pct) => `MSP से ₹${diff} अधिक (+${pct}%)`,
    belowMsp: diff => `MSP से ₹${Math.abs(diff)} कम — सरकारी खरीद केंद्र / e-NAM जांचें`,
    atMsp: 'सरकारी MSP के बराबर भाव',
    marketCol: 'मंडी',
    rangeCol: 'न्यूनतम–अधिकतम',
    modalCol: 'मॉडल भाव',
  },
  en: {
    badge: 'Live Mandi Rate vs. Official MSP',
    modalLabel: 'Modal Mandi Price',
    mspLabel: 'Official Govt MSP',
    perQtl: '/ quintal',
    staleTag: 'Recent record',
    aboveMsp: (diff, pct) => `₹${diff}/qtl above MSP (+${pct}%)`,
    belowMsp: diff => `₹${Math.abs(diff)}/qtl below MSP — check govt procurement / e-NAM`,
    atMsp: 'Trading at official MSP level',
    marketCol: 'Market',
    rangeCol: 'Min–Max',
    modalCol: 'Modal',
  },
}

function fmtInr(num) {
  if (num == null || Number.isNaN(Number(num))) return '—'
  return `₹${Number(num).toLocaleString('en-IN')}`
}

export default function MandiMspCard({ insight, lang = 'en' }) {
  if (!insight || (!insight.latest_modal_inr && !insight.msp_inr)) return null
  const t = COPY[lang] || COPY.en
  const records = Array.isArray(insight.records) ? insight.records : []
  const status = insight.msp_status

  const signalStyle =
    status === 'above_msp'
      ? 'bg-light-surface-variant text-light-primary border-light-primary/25'
      : status === 'below_msp'
        ? 'bg-light-secondary-container text-light-on-secondary-container border-light-secondary/30'
        : 'bg-light-surface-container text-light-on-surface-variant border-light-outline-variant/50'

  const SignalIcon =
    status === 'above_msp' ? ArrowUpRight : status === 'below_msp' ? ArrowDownRight : Minus

  const signalText =
    status === 'above_msp'
      ? t.aboveMsp(insight.diff_inr, insight.diff_pct)
      : status === 'below_msp'
        ? t.belowMsp(insight.diff_inr)
        : status === 'at_msp'
          ? t.atMsp
          : ''

  return (
    <section className="rounded-xl bg-light-surface-container-lowest border border-light-outline-variant/60 p-3.5 flex flex-col gap-2.5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-light-outline-variant/35">
        <div className="inline-flex items-center gap-1.5 text-light-primary font-body text-label-sm font-bold">
          <TrendingUp className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>
            {t.badge}
            {insight.crop ? ` • ${insight.crop}` : ''}
          </span>
        </div>

        <div className="flex items-center gap-1.5 font-body text-xs text-light-on-surface-variant">
          {insight.as_of_date && <span>{formatLocalDate(insight.as_of_date, lang)}</span>}
          {insight.is_stale && (
            <span className="px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-semibold">
              {t.staleTag}
            </span>
          )}
        </div>
      </div>

      {/* Stat Tiles: Modal Mandi Rate vs Official PIB MSP */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        {insight.latest_modal_inr != null && (
          <div className="rounded-lg bg-light-surface-container-low p-3 flex flex-col gap-0.5">
            <span className="font-body text-xs text-light-on-surface-variant">
              {t.modalLabel}
              {insight.latest_market ? ` (${insight.latest_market})` : ''}
            </span>
            <span className="font-body text-headline-md text-light-on-surface leading-tight">
              {fmtInr(insight.latest_modal_inr)}{' '}
              <span className="text-xs font-normal text-light-on-surface-variant">{t.perQtl}</span>
            </span>
          </div>
        )}

        {insight.msp_inr != null && (
          <div className="rounded-lg bg-light-surface-container-low p-3 flex flex-col gap-0.5">
            <span className="inline-flex items-center gap-1 font-body text-xs text-light-on-surface-variant">
              <Landmark className="w-3.5 h-3.5 text-light-primary" aria-hidden="true" />
              <span>
                {t.mspLabel}
                {insight.msp_season ? ` (${insight.msp_season})` : ''}
              </span>
            </span>
            <span className="font-body text-headline-md text-light-primary leading-tight">
              {fmtInr(insight.msp_inr)}{' '}
              <span className="text-xs font-normal text-light-on-surface-variant">{t.perQtl}</span>
            </span>
          </div>
        )}
      </div>

      {/* Above / Below MSP Comparison Signal */}
      {signalText && (
        <div
          className={`rounded-md border px-3 py-2 flex items-center gap-1.5 font-body text-xs font-semibold ${signalStyle}`}
        >
          <SignalIcon className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>{signalText}</span>
        </div>
      )}

      {/* Compact Mandi Table */}
      {records.length > 0 && (
        <div className="overflow-x-auto pt-0.5">
          <table className="w-full text-left font-body text-xs border-collapse">
            <thead>
              <tr className="text-light-on-surface-variant border-b border-light-outline-variant/40">
                <th className="py-1.5 pr-2 font-semibold">{t.marketCol}</th>
                <th className="py-1.5 px-2 font-semibold">{t.rangeCol}</th>
                <th className="py-1.5 pl-2 text-right font-semibold">{t.modalCol}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-light-outline-variant/25 text-light-on-surface">
              {records.map((rec, idx) => (
                <tr key={idx}>
                  <td className="py-1.5 pr-2 font-medium">
                    {rec.market}
                    {rec.district && rec.district !== rec.market ? `, ${rec.district}` : ''}
                  </td>
                  <td className="py-1.5 px-2 text-light-on-surface-variant tabular-nums">
                    {rec.min_inr != null && rec.max_inr != null
                      ? `${fmtInr(rec.min_inr)} – ${fmtInr(rec.max_inr)}`
                      : '—'}
                  </td>
                  <td className="py-1.5 pl-2 text-right font-semibold text-light-primary tabular-nums">
                    {fmtInr(rec.modal_inr)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
