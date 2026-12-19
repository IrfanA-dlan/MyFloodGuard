<script setup lang="ts">
import type { TermDegree } from '~/types/api'

const props = withDefaults(
  defineProps<{
    title: string
    unit?: string
    degrees: TermDegree[]
  }>(),
  {
    unit: '',
  },
)

const rows = computed(() =>
  props.degrees.map((item) => ({
    term: item.term,
    label: formatTerm(item.term),
    degree: item.degree,
    width: `${Math.max(item.degree * 100, item.degree > 0 ? 2 : 0)}%`,
  })),
)
</script>

<template>
  <div class="degree-bars">
    <div class="bars-head">
      <span class="bars-title">{{ title }}</span>
      <span v-if="unit" class="bars-unit mono">{{ unit }}</span>
    </div>
    <div v-for="row in rows" :key="row.term" class="bar-row">
      <span class="bar-label">{{ row.label }}</span>
      <div class="bar-track">
        <div class="bar-fill" :style="{ width: row.width }" />
      </div>
      <span class="bar-value mono" :class="{ zero: row.degree === 0 }">
        {{ row.degree.toFixed(2) }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.degree-bars {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
  padding: 12px 14px;
  border: 1px solid var(--rule);
  border-radius: var(--radius-sm);
  background: var(--surface-2);
}

.bars-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 2px;
}

.bars-title {
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
}

.bars-unit {
  color: var(--muted);
  font-size: 10.5px;
}

.bar-row {
  display: grid;
  grid-template-columns: 88px minmax(0, 1fr) 38px;
  align-items: center;
  gap: 9px;
}

.bar-label {
  overflow: hidden;
  color: var(--ink-2);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bar-track {
  height: 6px;
  overflow: hidden;
  border-radius: 2px;
  background: var(--surface-3);
}

.bar-fill {
  height: 100%;
  border-radius: 2px;
  background: var(--accent);
  transition: width 0.2s ease;
}

.bar-value {
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 500;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.bar-value.zero {
  color: var(--muted);
  opacity: 0.65;
}
</style>
