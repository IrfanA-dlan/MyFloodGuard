/** Shared ECharts styling so every chart matches the instrument look. */

export const CHART_FONT = "'IBM Plex Sans', 'Segoe UI', system-ui, sans-serif"
export const CHART_MONO = "'IBM Plex Mono', 'Cascadia Mono', Consolas, monospace"

export const chartColors = {
  ink: '#14211e',
  ink2: '#33423e',
  muted: '#56645e',
  rule: '#d9d8cf',
  ruleStrong: '#878b82',
  grid: '#e6e5dd',
  accent: '#0e4c5c',
  accentMid: '#6ba7bc',
  accentLight: '#a6cad7',
  neutral: '#7a8680',
  surface: '#ffffff',
  tooltipBg: '#14211e',
  tooltipText: '#f6f5f1',
}

export const axisLabelStyle = {
  color: chartColors.muted,
  fontSize: 10.5,
  fontFamily: CHART_MONO,
}

export const axisNameStyle = {
  color: chartColors.muted,
  fontSize: 11,
  fontFamily: CHART_FONT,
  fontWeight: 500,
}

export const axisLineStyle = {
  lineStyle: { color: chartColors.rule },
}

export const splitLineStyle = {
  lineStyle: { color: chartColors.grid, type: 'dashed' as const },
}

export const legendStyle = {
  top: 0,
  left: 0,
  icon: 'roundRect',
  itemGap: 16,
  itemWidth: 14,
  itemHeight: 4,
  textStyle: {
    color: chartColors.ink2,
    fontFamily: CHART_FONT,
    fontSize: 12,
    fontWeight: 500,
  },
  pageTextStyle: { color: chartColors.muted, fontFamily: CHART_FONT, fontSize: 11 },
  pageIconColor: chartColors.accent,
  pageIconInactiveColor: chartColors.ruleStrong,
}

export const tooltipBase = {
  backgroundColor: chartColors.tooltipBg,
  borderWidth: 0,
  padding: [8, 10] as [number, number],
  textStyle: {
    color: chartColors.tooltipText,
    fontFamily: CHART_FONT,
    fontSize: 12,
  },
  extraCssText: 'border-radius: 4px; box-shadow: 0 4px 14px rgba(20, 33, 30, 0.18);',
}

/** Escape data values before interpolating them into a tooltip formatter. */
export function escapeHtml(value: unknown): string {
  return String(value ?? '').replace(
    /[&<>"']/g,
    (char) =>
      ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      })[char]!,
  )
}
