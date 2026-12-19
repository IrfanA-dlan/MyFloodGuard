<script setup lang="ts">
import type { EChartsOption } from 'echarts'
import type { SurfaceData } from '~/types/api'
import {
  axisLabelStyle,
  axisLineStyle,
  axisNameStyle,
  chartColors,
  CHART_FONT,
  CHART_MONO,
  escapeHtml,
  tooltipBase,
} from '~/utils/chart'

const props = defineProps<{
  surfaces: SurfaceData[]
}>()

const selectedId = ref<string>(props.surfaces[0]?.id ?? '')
const view = ref<'heatmap' | 'surface3d'>('heatmap')
const glReady = ref(false)
const glLoading = ref(false)
const glError = ref<string | null>(null)

const sliceItems = computed(() =>
  props.surfaces.map((surface) => ({ value: surface.id, label: surface.title })),
)

const viewItems = [
  { value: 'heatmap', label: '2D heatmap' },
  { value: 'surface3d', label: '3D surface' },
]

const current = computed<SurfaceData | null>(
  () =>
    props.surfaces.find((surface) => surface.id === selectedId.value) ??
    props.surfaces[0] ??
    null,
)

watch(
  () => props.surfaces,
  (surfaces) => {
    if (surfaces.length && !surfaces.some((s) => s.id === selectedId.value)) {
      selectedId.value = surfaces[0]!.id
    }
  },
)

const riskRamp = TIER_ORDER.map((code) => tierStyle(code).color)

const zExtent = computed(() => {
  const surface = current.value
  if (!surface) return { min: 0, max: 100 }
  let min = Number.POSITIVE_INFINITY
  let max = Number.NEGATIVE_INFINITY
  for (const row of surface.z) {
    for (const value of row) {
      if (value < min) min = value
      if (value > max) max = value
    }
  }
  if (!Number.isFinite(min) || !Number.isFinite(max)) return { min: 0, max: 100 }
  return { min: Math.floor(min * 10) / 10, max: Math.ceil(max * 10) / 10 }
})

async function ensureGl() {
  if (glReady.value || glLoading.value) return
  glLoading.value = true
  glError.value = null
  try {
    await import('echarts-gl')
    glReady.value = true
  } catch {
    glError.value =
      'The 3D surface library could not be loaded. The 2D heatmap shows the same data.'
  } finally {
    glLoading.value = false
  }
}

function selectView(next: string) {
  if (next !== 'heatmap' && next !== 'surface3d') return
  view.value = next
  if (next === 'surface3d') void ensureGl()
}

const heatmapOption = computed<EChartsOption | null>(() => {
  const surface = current.value
  if (!surface) return null

  const xLabels = surface.x.values.map((value) => formatNumber(value, 1))
  const yLabels = surface.y.values.map((value) => formatNumber(value, 1))
  const data: [number, number, number][] = []
  surface.z.forEach((row, yIndex) => {
    row.forEach((value, xIndex) => {
      data.push([xIndex, yIndex, Number(value.toFixed(2))])
    })
  })

  const option = {
    animationDuration: 250,
    textStyle: { fontFamily: CHART_FONT },
    tooltip: {
      ...tooltipBase,
      position: 'top',
      formatter: (params: { value?: [number, number, number] }) => {
        const value = params.value
        if (!value) return ''
        const xValue = surface.x.values[value[0]] ?? 0
        const yValue = surface.y.values[value[1]] ?? 0
        return [
          `<strong>${escapeHtml(surface.x.label)}:</strong> ${formatNumber(xValue, 1)} ${escapeHtml(surface.x.unit)}`,
          `<strong>${escapeHtml(surface.y.label)}:</strong> ${formatNumber(yValue, 1)} ${escapeHtml(surface.y.unit)}`,
          `<strong>Risk score:</strong> ${value[2].toFixed(2)}`,
        ].join('<br/>')
      },
    },
    grid: { left: 64, right: 16, top: 12, bottom: 96 },
    xAxis: {
      type: 'category',
      data: xLabels,
      name: `${surface.x.label} (${surface.x.unit})`,
      nameLocation: 'middle',
      nameGap: 28,
      nameTextStyle: axisNameStyle,
      axisLabel: { ...axisLabelStyle, interval: 3 },
      axisLine: axisLineStyle,
      axisTick: { show: false },
      splitArea: { show: false },
    },
    yAxis: {
      type: 'category',
      data: yLabels,
      name: `${surface.y.label} (${surface.y.unit})`,
      nameLocation: 'middle',
      nameGap: 42,
      nameTextStyle: axisNameStyle,
      axisLabel: { ...axisLabelStyle, interval: 3 },
      axisLine: axisLineStyle,
      axisTick: { show: false },
      splitArea: { show: false },
    },
    visualMap: {
      min: zExtent.value.min,
      max: zExtent.value.max,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: 6,
      inRange: { color: riskRamp },
      text: ['High risk', 'Low risk'],
      textStyle: { color: chartColors.muted, fontSize: 11, fontFamily: CHART_FONT },
    },
    series: [
      {
        name: 'Risk score',
        type: 'heatmap',
        data,
        progressive: 0,
        itemStyle: {
          borderColor: 'rgba(255, 255, 255, 0.45)',
          borderWidth: 0.5,
        },
        emphasis: {
          itemStyle: { borderColor: chartColors.ink, borderWidth: 1.2 },
        },
      },
    ],
  }
  return option as unknown as EChartsOption
})

const surfaceOption = computed<EChartsOption | null>(() => {
  const surface = current.value
  if (!surface || !glReady.value) return null

  const points: [number, number, number][] = []
  surface.z.forEach((row, yIndex) => {
    row.forEach((value, xIndex) => {
      points.push([
        surface.x.values[xIndex] ?? 0,
        surface.y.values[yIndex] ?? 0,
        value,
      ])
    })
  })

  const axisLabel3d = {
    color: chartColors.muted,
    fontSize: 10,
    fontFamily: CHART_MONO,
  }
  const axisName3d = {
    color: chartColors.ink2,
    fontSize: 11,
    fontFamily: CHART_FONT,
    fontWeight: 500,
  }
  const splitLine3d = {
    lineStyle: { color: 'rgba(86, 100, 94, 0.22)' },
  }

  const option = {
    textStyle: { fontFamily: CHART_FONT },
    tooltip: tooltipBase,
    visualMap: {
      show: true,
      dimension: 2,
      min: zExtent.value.min,
      max: zExtent.value.max,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: 4,
      inRange: { color: riskRamp },
      text: ['High risk', 'Low risk'],
      textStyle: { color: chartColors.muted, fontSize: 11, fontFamily: CHART_FONT },
    },
    xAxis3D: {
      type: 'value',
      name: `${surface.x.label} (${surface.x.unit})`,
      nameTextStyle: axisName3d,
      axisLabel: axisLabel3d,
      splitLine: splitLine3d,
    },
    yAxis3D: {
      type: 'value',
      name: `${surface.y.label} (${surface.y.unit})`,
      nameTextStyle: axisName3d,
      axisLabel: axisLabel3d,
      splitLine: splitLine3d,
    },
    zAxis3D: {
      type: 'value',
      name: 'Risk score',
      nameTextStyle: axisName3d,
      axisLabel: axisLabel3d,
      splitLine: splitLine3d,
    },
    grid3D: {
      boxWidth: 110,
      boxDepth: 90,
      boxHeight: 68,
      viewControl: {
        autoRotate: false,
        distance: 205,
        alpha: 22,
        beta: 34,
        minDistance: 130,
        maxDistance: 340,
      },
      light: {
        main: { intensity: 1.15, shadow: false, alpha: 40, beta: 30 },
        ambient: { intensity: 0.45 },
      },
      axisPointer: { show: false },
      splitLine: splitLine3d,
    },
    series: [
      {
        type: 'surface',
        data: points,
        shading: 'color',
        wireframe: {
          show: true,
          lineStyle: { color: 'rgba(255, 255, 255, 0.24)', width: 0.6 },
        },
      },
    ],
  }
  return option as unknown as EChartsOption
})
</script>

<template>
  <div v-if="current" class="surface-view">
    <div class="surface-toolbar">
      <UnderlineTabs
        :model-value="selectedId"
        :items="sliceItems"
        label="Control surface slice"
        controls="surface-panel"
        size="sm"
        @update:model-value="selectedId = $event"
      />
      <UnderlineTabs
        :model-value="view"
        :items="viewItems"
        label="View mode"
        as="group"
        @update:model-value="selectView"
      />
    </div>

    <p v-if="view === 'surface3d' && glReady && !glError" class="view-hint">
      Drag to rotate; scroll or pinch to zoom.
    </p>

    <p class="surface-meta">
      <span v-for="item in current.fixed" :key="item.key" class="fixed-note">
        {{ item.label }} held fixed at
        <strong class="mono">{{ formatNumber(item.value) }} {{ item.unit }}</strong>
      </span>
    </p>

    <div
      id="surface-panel"
      role="tabpanel"
      aria-label="Control surface chart"
    >
      <template v-if="view === 'heatmap'">
        <BaseChart
          v-if="heatmapOption"
          :option="heatmapOption"
          height="420px"
          :aria-label="`Heatmap of flood risk score for ${current.title}`"
        />
      </template>
      <template v-else>
        <div v-if="glError" class="notice notice-warn">{{ glError }}</div>
        <div v-else-if="glLoading || !glReady" class="inline-loading gl-loading">
          <span class="spinner" aria-hidden="true" />
          Loading 3D surface…
        </div>
        <BaseChart
          v-else-if="surfaceOption"
          :option="surfaceOption"
          height="480px"
          :aria-label="`3D surface of flood risk score for ${current.title}`"
        />
      </template>
    </div>
  </div>
  <div v-else class="notice notice-info">Surface data is not available.</div>
</template>

<style scoped>
.surface-view {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.surface-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px 20px;
}

.view-hint {
  margin: -2px 0 0;
  color: var(--muted);
  font-size: 12px;
}

.surface-meta {
  color: var(--muted);
  font-size: 12.5px;
}

.fixed-note strong {
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 500;
}

.gl-loading {
  justify-content: center;
  height: 320px;
}
</style>
