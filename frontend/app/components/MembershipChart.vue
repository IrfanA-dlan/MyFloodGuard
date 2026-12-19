<script setup lang="ts">
import type { EChartsOption } from 'echarts'
import type { MembershipVariable } from '~/types/api'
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
  variable: MembershipVariable
}>()

function colorFor(index: number, termName: string, variable: MembershipVariable): string {
  if (variable.role === 'output') return riskTermColor(termName)
  return inputTermColor(index, variable.terms.length)
}

const chartOption = computed<EChartsOption>(() => {
  const variable = props.variable
  const series = variable.terms.map((term, index) => {
    const color = colorFor(index, term.name, variable)
    return {
      name: formatTerm(term.name),
      type: 'line' as const,
      showSymbol: false,
      smooth: false,
      data: variable.x.map((x, pointIndex) => [x, term.y[pointIndex] ?? 0]),
      lineStyle: { width: 2, color },
      itemStyle: { color },
      emphasis: { focus: 'series' as const },
    }
  })

  const xAxisName =
    variable.role === 'output'
      ? `${variable.label} (0–100)`
      : `${variable.label} (${variable.unit})`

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
      valueFormatter: (value: unknown) => Number(value).toFixed(2),
    },
    legend: {
      ...legendStyle,
      type: 'scroll',
    },
    grid: { left: 52, right: 14, top: 38, bottom: 42 },
    xAxis: {
      type: 'value',
      min: variable.range[0],
      max: variable.range[1],
      name: xAxisName,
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
    series,
  }
  return option as unknown as EChartsOption
})
</script>

<template>
  <BaseChart
    :option="chartOption"
    height="310px"
    :aria-label="`Membership functions for ${variable.label}`"
  />
</template>
