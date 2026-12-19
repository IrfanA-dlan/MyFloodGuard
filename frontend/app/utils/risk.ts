import type { TierCode } from '~/types/api'

export interface TierStyle {
  /** Solid mark colour: chart lines, bars, scale bands. */
  color: string
  /** Tinted background for chips and chart bands. */
  soft: string
  /** Text colour that passes AA on `soft`. */
  ink: string
}

export const TIER_ORDER: TierCode[] = ['SAFE', 'WATCH', 'ALERT', 'WARNING', 'SEVERE']

export const TIER_STYLES: Record<TierCode, TierStyle> = {
  SAFE: { color: '#2f7d52', soft: '#e7f1ea', ink: '#1e5737' },
  WATCH: { color: '#a36f08', soft: '#f6eed8', ink: '#6f4c05' },
  ALERT: { color: '#c05a1e', soft: '#f8e9dd', ink: '#873f12' },
  WARNING: { color: '#b03a2e', soft: '#f7e3df', ink: '#7e261d' },
  SEVERE: { color: '#7c1f31', soft: '#f1dfe3', ink: '#5f1726' },
}

const UNKNOWN_STYLE: TierStyle = { color: '#56645e', soft: '#eceae3', ink: '#33423e' }

export function tierStyle(code: string): TierStyle {
  return TIER_STYLES[code as TierCode] ?? UNKNOWN_STYLE
}

/** Output fuzzy terms map one-to-one onto the risk tiers. */
const RISK_TERM_TO_TIER: Record<string, TierCode> = {
  Very_Low: 'SAFE',
  Low: 'WATCH',
  Moderate: 'ALERT',
  High: 'WARNING',
  Severe: 'SEVERE',
}

export function riskTermStyle(term: string): TierStyle {
  const tier = RISK_TERM_TO_TIER[term]
  return tier ? TIER_STYLES[tier] : UNKNOWN_STYLE
}

export function riskTermColor(term: string): string {
  return riskTermStyle(term).color
}

/** Soft chip colours for a risk term (risk colours stay reserved for risk). */
export function riskTermBadge(term: string): { backgroundColor: string; color: string } {
  const style = riskTermStyle(term)
  return { backgroundColor: style.soft, color: style.ink }
}

/**
 * Cool sequential ramp for input membership terms. Ordered terms go from
 * light to dark, keeping the warm risk palette exclusive to flood risk.
 */
const INPUT_TERM_RAMPS: Record<number, string[]> = {
  3: ['#7fb2c4', '#2c7d96', '#0d4559'],
  4: ['#a6cad7', '#6ba7bc', '#2c7d96', '#0d4559'],
  5: ['#bcd8e2', '#88b7c9', '#4f93a9', '#226b83', '#0d4559'],
}

export function inputTermColor(index: number, count: number): string {
  const ramp = INPUT_TERM_RAMPS[count] ?? INPUT_TERM_RAMPS[5]!
  return ramp[Math.min(Math.max(index, 0), ramp.length - 1)]!
}

/** "Very_Heavy" -> "Very Heavy" for display only. */
export function formatTerm(term: string): string {
  return term.replace(/_/g, ' ')
}

export function formatScore(score: number | null | undefined, digits = 2): string {
  if (score === null || score === undefined || !Number.isFinite(score)) return '—'
  return score.toFixed(digits)
}

export function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—'
  return Number.isInteger(value) ? String(value) : value.toFixed(digits)
}

/** Shorten an ISO timestamp for labels: "2026-12-01 02:00". */
export function formatTimestampShort(timestamp: string): string {
  const normalized = timestamp.replace('T', ' ')
  return normalized.length >= 16 ? normalized.slice(0, 16) : normalized
}
