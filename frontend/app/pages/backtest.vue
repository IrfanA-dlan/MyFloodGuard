<script setup lang="ts">
import type { EChartsOption } from 'echarts'
import type {
  BacktestEvent,
  BacktestEventResponse,
  BacktestEventsResponse,
  BacktestPoint,
} from '~/types/api'
import {
  axisLabelStyle,
  axisLineStyle,
  chartColors,
  CHART_FONT,
  escapeHtml,
  legendStyle,
  splitLineStyle,
  tooltipBase,
} from '~/utils/chart'

const { apiFetch } = useApi()
const { meta, load: loadMeta } = useFisMeta()

useHead({ title: 'Historical check · MyFloodGuard' })

const loadingEvents = ref(true)
const eventsError = ref<string | null>(null)
const events = ref<BacktestEvent[]>([])
const selectedEventId = ref('')

const detailLoading = ref(false)
const detailError = ref<string | null>(null)
const detail = ref<BacktestEventResponse | null>(null)
let detailSeq = 0

const tiers = computed(() => meta.value?.tiers ?? [])

const selectedEvent = computed(
  () => events.value.find((item) => item.id === selectedEventId.value) ?? null,
)

const points = computed<BacktestPoint[]>(() => detail.value?.points ?? [])

const tierCounts = computed(() => {
  const counts = detail.value?.summary.tier_counts
  return tiers.value.map((tier) => ({
    ...tier,
    count: counts?.[tier.code] ?? 0,
  }))
})

const tierSegments = computed(() => {
  const total = detail.value?.summary.rows || points.value.length
  if (!total) return []
  return tierCounts.value
    .filter((tier) => tier.count > 0)
    .map((tier) => ({
      code: tier.code,
      width: `${(tier.count / total) * 100}%`,
      color: tierStyle(tier.code).color,
    }))
})

const tierBarLabel = computed(() =>
  tierCounts.value.map((tier) => `${tier.code} ${tier.count}`).join(', '),
)

async function loadEvents() {
  loadingEvents.value = true
  eventsError.value = null
  try {
    await loadMeta()
    const data = await apiFetch<BacktestEventsResponse>('/api/backtest/events')
    events.value = data.events
    if (
      data.events.length &&
      !data.events.some((item) => item.id === selectedEventId.value)
    ) {
      selectedEventId.value = data.events[0]!.id
    }
    if (selectedEventId.value) await loadEvent(selectedEventId.value)
  } catch (err) {
    eventsError.value = parseApiError(err).message
  } finally {
    loadingEvents.value = false
  }
}

async function loadEvent(eventId: string) {
  if (!eventId) return
  const seq = ++detailSeq
  detailLoading.value = true
  detailError.value = null
  try {
    const data = await apiFetch<BacktestEventResponse>(
      `/api/backtest/events/${encodeURIComponent(eventId)}`,
    )
    if (seq !== detailSeq) return
    detail.value = data
  } catch (err) {
    if (seq !== detailSeq) return
    detailError.value = parseApiError(err).message
  } finally {
    if (seq === detailSeq) detailLoading.value = false
  }
}

function selectEvent(eventId: string) {
  if (selectedEventId.value === eventId) return
  selectedEventId.value = eventId
  detail.value = null
  void loadEvent(eventId)
}

function onEventSelect(event: Event) {
  selectEvent((event.target as HTMLSelectElement).value)
}

function downloadCsv() {
  if (!detail.value) return
  const header = [
    'timestamp',
    'rainfall_intensity',
    'cumulative_rain',
    'water_level',
    'score',
    'tier',
  ]
  const lines = [header.join(',')]
  for (const point of detail.value.points) {
    lines.push(
      [
        point.timestamp,
        point.rainfall_intensity,
        point.cumulative_rain,
        point.water_level,
        point.score,
        point.tier,
      ].join(','),
    )
  }
  const blob = new Blob([lines.join('\n') + '\n'], {
    type: 'text/csv;charset=utf-8',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${detail.value.event.id}-floodguard-backtest.csv`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

const rainWaterOption = computed<EChartsOption | null>(() => {
  const items = points.value
  if (!items.length) return null
  const labels = items.map((point) => formatTimestampShort(point.timestamp))
  const option = {
    animationDuration: 300,
    textStyle: { fontFamily: CHART_FONT },
    tooltip: {
      ...tooltipBase,
      trigger: 'axis',
      confine: true,
      axisPointer: {
        type: 'line',
        lineStyle: { color: chartColors.ruleStrong },
      },
    },
    legend: { ...legendStyle, top: 0, left: 0 },
    grid: { left: 44, right: 48, top: 60, bottom: 30 },
    xAxis: {
      type: 'category',
      data: labels,
      axisLabel: { ...axisLabelStyle, hideOverlap: true },
      axisLine: axisLineStyle,
      axisTick: { show: false },
    },
    yAxis: [
      {
        type: 'value',
        axisLabel: axisLabelStyle,
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: splitLineStyle,
      },
      {
        type: 'value',
        min: 0,
        max: 120,
        axisLabel: axisLabelStyle,
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: 'Rainfall (mm/h)',
        type: 'bar',
        data: items.map((point) => point.rainfall_intensity),
        itemStyle: { color: chartColors.accentLight, borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 12,
      },
      {
        name: '3-hour rainfall (mm)',
        type: 'line',
        data: items.map((point) => point.cumulative_rain),
        showSymbol: false,
        lineStyle: { width: 2, color: chartColors.accent },
        itemStyle: { color: chartColors.accent },
      },
      {
        name: 'Water level (%)',
        type: 'line',
        yAxisIndex: 1,
        data: items.map((point) => point.water_level),
        showSymbol: false,
        lineStyle: { width: 1.8, color: chartColors.neutral, type: 'dashed' },
        itemStyle: { color: chartColors.neutral },
      },
    ],
  }
  return option as unknown as EChartsOption
})

const scoreOption = computed<EChartsOption | null>(() => {
  const items = points.value
  if (!items.length) return null
  const labels = items.map((point) => formatTimestampShort(point.timestamp))
  const tierBands = tiers.value.map((tier) => [
    {
      yAxis: tier.lower_bound,
      itemStyle: { color: tierStyle(tier.code).soft },
    },
    { yAxis: tier.upper_bound },
  ])

  const option = {
    animationDuration: 300,
    textStyle: { fontFamily: CHART_FONT },
    tooltip: {
      ...tooltipBase,
      trigger: 'axis',
      confine: true,
      axisPointer: {
        type: 'line',
        lineStyle: { color: chartColors.ruleStrong },
      },
      formatter: (params: unknown) => {
        const list = (Array.isArray(params) ? params : [params]) as {
          dataIndex?: number
        }[]
        const dataIndex = list[0]?.dataIndex
        const point = dataIndex !== undefined ? items[dataIndex] : undefined
        if (!point) return ''
        return [
          `<strong>${escapeHtml(formatTimestampShort(point.timestamp))}</strong>`,
          `Risk score: ${formatScore(point.score)} (${escapeHtml(point.tier)})`,
          `Rainfall: ${formatNumber(point.rainfall_intensity)} mm/h`,
          `3-hour rainfall: ${formatNumber(point.cumulative_rain)} mm`,
          `Water level: ${formatNumber(point.water_level)} %`,
        ].join('<br/>')
      },
    },
    grid: { left: 48, right: 16, top: 18, bottom: 30 },
    xAxis: {
      type: 'category',
      data: labels,
      axisLabel: { ...axisLabelStyle, hideOverlap: true },
      axisLine: axisLineStyle,
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      interval: 20,
      axisLabel: axisLabelStyle,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: splitLineStyle,
    },
    series: [
      {
        name: 'Risk score',
        type: 'line',
        data: items.map((point) => point.score),
        showSymbol: false,
        smooth: false,
        lineStyle: { width: 2, color: chartColors.ink },
        itemStyle: { color: chartColors.ink },
        markArea: { silent: true, data: tierBands },
      },
    ],
  }
  return option as unknown as EChartsOption
})

onMounted(() => {
  void loadEvents()
})
</script>

<template>
  <div class="container">
    <PageHeader
      title="Historical check"
      lead="Hourly readings from past events scored with the same fuzzy model. Compare dry and storm periods and see when the advisory rises through the risk tiers."
    />

    <StatePanel v-if="loadingEvents" loading>
      Checking for historical datasets…
    </StatePanel>

    <StatePanel
      v-else-if="eventsError"
      tone="error"
      title="Could not load historical events"
    >
      <p>{{ eventsError }}</p>
      <template #actions>
        <button type="button" class="btn btn-secondary" @click="loadEvents">
          Try again
        </button>
      </template>
    </StatePanel>

    <div v-else-if="!events.length" class="panel empty-panel">
      <h2 class="panel-title">No historical events yet</h2>
      <p class="empty-lead">
        The backend reads event metadata from <code>data/events.json</code> and
        one hourly CSV per event from <code>data/events/</code>. Add those files
        and this page fills in automatically.
      </p>
      <pre class="code-block">data/events.json
data/events/&lt;event-id&gt;.csv

# CSV columns
timestamp,rainfall_intensity,cumulative_rain,water_level</pre>
      <p class="hint">
        Each row is validated against the model's input ranges and scored with
        the same <code>FloodRiskAdvisor</code> as the Advisor page. Raw
        downloads stay in <code>data/raw/</code>.
      </p>
    </div>

    <div v-else class="backtest-stack">
      <section class="panel event-panel" aria-label="Dataset selection">
        <div class="event-picker">
          <label class="field-label" for="event-select">Dataset</label>
          <select
            id="event-select"
            class="select event-select"
            :value="selectedEventId"
            @change="onEventSelect"
          >
            <option v-for="event in events" :key="event.id" :value="event.id">
              {{ event.title }}<template v-if="event.kind"> · {{ event.kind }}</template>
            </option>
          </select>
        </div>

        <dl v-if="selectedEvent" class="event-meta">
          <div v-if="selectedEvent.location" class="meta-pair">
            <dt>Location</dt>
            <dd>{{ selectedEvent.location }}</dd>
          </div>
          <div
            v-if="selectedEvent.period_start || selectedEvent.period_end"
            class="meta-pair"
          >
            <dt>Period</dt>
            <dd class="mono meta-period">
              {{ formatTimestampShort(selectedEvent.period_start ?? '?') }} –
              {{ formatTimestampShort(selectedEvent.period_end ?? '?') }}
            </dd>
          </div>
          <div v-if="selectedEvent.source" class="meta-pair">
            <dt>Source</dt>
            <dd>{{ selectedEvent.source }}</dd>
          </div>
          <div v-if="selectedEvent.notes" class="meta-pair">
            <dt>Notes</dt>
            <dd>{{ selectedEvent.notes }}</dd>
          </div>
        </dl>
      </section>

      <StatePanel v-if="detailLoading" loading>
        Scoring historical readings with the fuzzy model…
      </StatePanel>

      <StatePanel
        v-else-if="detailError"
        tone="error"
        title="Could not score this dataset"
      >
        <p>{{ detailError }}</p>
        <template #actions>
          <button
            type="button"
            class="btn btn-secondary"
            @click="loadEvent(selectedEventId)"
          >
            Try again
          </button>
        </template>
      </StatePanel>

      <template v-else-if="detail">
        <div class="stat-strip">
          <div class="stat-cell">
            <span class="stat-label">Readings</span>
            <span class="stat-value">{{ detail.summary.rows }}</span>
            <span class="stat-sub">
              <template v-if="detail.summary.first_timestamp">
                {{ formatTimestampShort(detail.summary.first_timestamp) }} –
                {{ formatTimestampShort(detail.summary.last_timestamp ?? '') }}
              </template>
              <template v-else>No rows in this dataset</template>
            </span>
          </div>

          <div class="stat-cell">
            <span class="stat-label">Peak risk score</span>
            <div class="stat-value-row">
              <span class="stat-value">
                {{ formatScore(detail.summary.max_score) }}
              </span>
              <TierBadge
                v-if="detail.summary.max_tier"
                :tier="detail.summary.max_tier"
                size="sm"
              />
            </div>
            <span class="stat-sub mono">
              {{
                detail.summary.max_score_timestamp
                  ? formatTimestampShort(detail.summary.max_score_timestamp)
                  : '—'
              }}
            </span>
          </div>

          <div class="stat-cell">
            <span class="stat-label">Readings per tier</span>
            <div
              v-if="tierSegments.length"
              class="tier-bar"
              role="img"
              :aria-label="`Readings by tier: ${tierBarLabel}`"
            >
              <span
                v-for="segment in tierSegments"
                :key="segment.code"
                class="tier-bar-seg"
                :style="{ width: segment.width, backgroundColor: segment.color }"
              />
            </div>
            <ul class="tier-counts">
              <li
                v-for="tier in tierCounts"
                :key="tier.code"
                class="tier-count"
                :style="{
                  backgroundColor: tierStyle(tier.code).soft,
                  color: tierStyle(tier.code).ink,
                }"
              >
                {{ tier.code }} <strong>{{ tier.count }}</strong>
              </li>
            </ul>
          </div>
        </div>

        <article class="panel chart-panel">
          <div class="chart-head">
            <div>
              <h2 class="panel-title">Rainfall and water level</h2>
              <p class="hint">
                Hourly rainfall, trailing 3-hour rainfall and normalised water
                level.
              </p>
            </div>
          </div>
          <BaseChart
            v-if="rainWaterOption"
            :option="rainWaterOption"
            height="320px"
            aria-label="Historical rainfall, 3-hour rainfall and water level chart"
          />
        </article>

        <article class="panel chart-panel">
          <div class="chart-head">
            <div>
              <h2 class="panel-title">Risk score over time</h2>
              <p class="hint">
                Centroid score for each reading, plotted over the five tier
                bands.
              </p>
            </div>
            <button
              type="button"
              class="btn btn-secondary btn-sm"
              @click="downloadCsv"
            >
              Download CSV
            </button>
          </div>
          <BaseChart
            v-if="scoreOption"
            :option="scoreOption"
            height="300px"
            aria-label="Historical flood risk score chart with tier bands"
          />
          <TierLegend
            v-if="tiers.length"
            :tiers="tiers"
            class="chart-legend"
          />
        </article>

        <p class="footnote">
          <strong>Limitations.</strong> The model is advisory, not a proven
          flood-forecasting system. A high score does not guarantee a flood will
          occur; compare results with known flood reports where available.
        </p>
      </template>
    </div>
  </div>
</template>

<style scoped>
.backtest-stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.empty-panel {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
}

.empty-lead {
  max-width: 68ch;
  color: var(--ink-2);
  font-size: 14px;
  line-height: 1.55;
}

.empty-panel .code-block {
  width: min(540px, 100%);
}

.event-picker {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.event-select {
  max-width: 560px;
}

.event-meta {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 10px 24px;
  margin: 14px 0 0;
  padding-top: 12px;
  border-top: 1px solid var(--rule);
}

.meta-pair {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.meta-pair dt {
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.meta-pair dd {
  margin: 0;
  overflow-wrap: anywhere;
  color: var(--ink-2);
  font-size: 13px;
  line-height: 1.45;
}

.meta-period {
  font-size: 12px;
}

.stat-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  background: var(--surface);
}

.stat-cell {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
  padding: 14px 18px;
}

.stat-cell + .stat-cell {
  border-left: 1px solid var(--rule);
}

.stat-label {
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.stat-value {
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 1.55rem;
  font-weight: 500;
  line-height: 1.15;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}

.stat-value-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.stat-sub {
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.4;
}

.tier-bar {
  display: flex;
  height: 8px;
  margin: 2px 0 4px;
  overflow: hidden;
  border-radius: 2px;
  background: var(--surface-3);
}

.tier-bar-seg {
  height: 100%;
}

.tier-counts {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 5px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.tier-count {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 10.5px;
  font-weight: 600;
  line-height: 1.3;
}

.tier-count strong {
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

.chart-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px 16px;
  margin-bottom: 10px;
}

.chart-head .panel-title {
  margin-bottom: 3px;
}

.chart-legend {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--rule);
}

@media (max-width: 860px) {
  .stat-strip {
    grid-template-columns: 1fr;
  }

  .stat-cell + .stat-cell {
    border-top: 1px solid var(--rule);
    border-left: 0;
  }
}

@media (max-width: 480px) {
  .empty-panel .code-block {
    overflow-wrap: anywhere;
    white-space: pre-wrap;
  }
}
</style>
