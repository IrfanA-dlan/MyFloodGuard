<script setup lang="ts">
import * as echarts from 'echarts'
import type { EChartsOption } from 'echarts'

const props = withDefaults(
  defineProps<{
    option: EChartsOption
    height?: string
    ariaLabel?: string
  }>(),
  {
    height: '320px',
    ariaLabel: 'Chart',
  },
)

const chartEl = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null
let observer: ResizeObserver | null = null
let fontsApplied = false

function render() {
  if (!chart && chartEl.value) {
    chart = echarts.init(chartEl.value)
  }
  if (chart && props.option) {
    chart.setOption(props.option, { notMerge: true })
  }
}

onMounted(() => {
  render()
  if (chartEl.value) {
    observer = new ResizeObserver(() => chart?.resize())
    observer.observe(chartEl.value)
  }
  // Canvas text is painted once, so redraw after the bundled fonts load.
  if (typeof document !== 'undefined' && document.fonts) {
    void document.fonts.ready.then(() => {
      if (!fontsApplied && chart && props.option) {
        fontsApplied = true
        chart.setOption(props.option, { notMerge: true })
      }
    })
  }
})

watch(
  () => props.option,
  () => render(),
  { deep: true },
)

onBeforeUnmount(() => {
  observer?.disconnect()
  observer = null
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div
    ref="chartEl"
    class="base-chart"
    :style="{ height }"
    role="img"
    :aria-label="ariaLabel"
  />
</template>

<style scoped>
.base-chart {
  width: 100%;
  min-height: 160px;
}
</style>
