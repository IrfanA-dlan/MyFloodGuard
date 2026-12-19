<script setup lang="ts">
import type { EChartsOption } from 'echarts'
import type { ActivationOutput } from '~/types/api'
import {
  axisLabelStyle,
  axisLineStyle,
  axisNameStyle,
  chartColors,
  CHART_FONT,
  legendStyle,
  splitLineStyle,
  tooltipBase,
} from '~/utils/chart'

const props = defineProps<{
  output: ActivationOutput
  score: number
}>()

const chartOption = computed<EChartsOption>(() => {
  const output = props.output

  const aggregateSeries = {
    name: 'Aggregated output',
    type: 'line' as const,
    showSymbol: false,
    smooth: false,
    data: output.x.map((x, index) => [x, output.aggregate[index] ?? 0]),
    lineStyle: { width: 2.2, color: chartColors.ink },
    itemStyle: { color: chartColors.ink },
    areaStyle: { color: 'rgba(14, 76, 92, 0.08)' },
    z: 4,
    markLine: {
      silent: true,
      symbol: 'none',
      lineStyle: { color: chartColors.ink, width: 1.2, type: 'dashed' as const },
      label: { show: false },
      data: [{ xAxis: props.score }],
    },
  }

  const termSeries = output.terms.map((term) => ({
    name: formatTerm(term.term),
    type: 'line' as const,
    showSymbol: false,
    smooth: false,
    data: output.x.map((x, index) => [x, term.y[index] ?? 0]),
    lineStyle: {
      width: 1.25,
      color: riskTermColor(term.term),
      type: 'dashed' as const,
      opacity: 0.8,
    },
    itemStyle: { color: riskTermColor(term.term) },
    emphasis: { focus: 'series' as const },
  }))

  const option = {
    animationDuration: 250,
    textStyle: { fontFamily: CHART_FONT },
    tooltip: {
      ...tooltipBase,
      trigger: 'axis',
      confine: true,
      axisPointer: {
        type: 'line',
        lineStyle: { color: chartColors.ruleStrong },
      },
      valueFormatter: (value: unknown) => Number(value).toFixed(2),
    },
    legend: {
      ...legendStyle,
      type: 'scroll',
      itemGap: 12,
    },
    grid: { left: 48, right: 14, top: 38, bottom: 42 },
    xAxis: {
      type: 'value',
      min: 0,
      max: 100,
      name: 'Risk score',
      nameLocation: 'middle',
      nameGap: 26,
      nameTextStyle: axisNameStyle,
      axisLabel: axisLabelStyle,
      axisLine: axisLineStyle,
      axisTick: { show: false },
      splitLine: { show: false },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 1,
      interval: 0.25,
      axisLabel: {
        ...axisLabelStyle,
        formatter: (value: number) => String(Number(value.toFixed(2))),
      },
      axisLine: axisLineStyle,
      axisTick: { show: false },
      splitLine: splitLineStyle,
    },
    series: [aggregateSeries, ...termSeries],
  }
  return option as unknown as EChartsOption
})
</script>

<template>
  <BaseChart
    :option="chartOption"
    height="290px"
    aria-label="Aggregated fuzzy output membership curve with the centroid score"
  />
</template>
