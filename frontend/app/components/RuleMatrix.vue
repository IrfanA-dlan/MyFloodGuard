<script setup lang="ts">
import type { RuleRecord } from '~/types/api'

const props = defineProps<{
  rules: RuleRecord[]
}>()

const waters = computed(() => [...new Set(props.rules.map((rule) => rule.water))])

const groups = computed(() => {
  const rainfallOrder = [...new Set(props.rules.map((rule) => rule.rainfall))]
  const cumulativeOrder = [...new Set(props.rules.map((rule) => rule.cumulative))]
  return rainfallOrder.map((rainfall) => ({
    rainfall,
    label: formatTerm(rainfall),
    rows: cumulativeOrder.map((cumulative) => ({
      cumulative,
      label: formatTerm(cumulative),
      cells: waters.value.map(
        (water) =>
          props.rules.find(
            (rule) =>
              rule.rainfall === rainfall &&
              rule.cumulative === cumulative &&
              rule.water === water,
          ) ?? null,
      ),
    })),
  }))
})
</script>

<template>
  <div
    class="table-wrap matrix-scroll"
    role="region"
    aria-label="Rule table, scroll sideways to view all columns"
    tabindex="0"
  >
    <table class="data-table rule-matrix">
      <thead>
        <tr>
          <th scope="col">Rainfall</th>
          <th scope="col">3-hour rainfall</th>
          <th v-for="water in waters" :key="water" scope="col">
            {{ formatTerm(water) }} water
          </th>
        </tr>
      </thead>
      <tbody>
        <template v-for="group in groups" :key="group.rainfall">
          <tr
            v-for="(row, rowIndex) in group.rows"
            :key="`${group.rainfall}-${row.cumulative}`"
            :class="{ 'group-end': rowIndex === group.rows.length - 1 }"
          >
            <th
              v-if="rowIndex === 0"
              scope="rowgroup"
              class="rain-cell"
              :rowspan="group.rows.length"
            >
              {{ group.label }}
            </th>
            <td class="cum-cell">{{ row.label }}</td>
            <td
              v-for="(rule, cellIndex) in row.cells"
              :key="cellIndex"
              class="risk-cell"
            >
              <span
                v-if="rule"
                class="risk-chip"
                :style="riskTermBadge(rule.risk)"
                :title="rule.label"
              >
                {{ formatTerm(rule.risk) }}
              </span>
              <span v-else class="muted">—</span>
            </td>
          </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.rule-matrix {
  min-width: 560px;
}

.rule-matrix tbody th,
.rule-matrix tbody td {
  border-bottom: 1px solid var(--rule);
  white-space: nowrap;
}

.rule-matrix tbody tr:last-child th,
.rule-matrix tbody tr:last-child td {
  border-bottom: 0;
}

.group-end th,
.group-end td {
  border-bottom-color: var(--rule-strong);
}

.rain-cell {
  border-right: 1px solid var(--rule);
  background: var(--surface-2);
  color: var(--ink);
  font-weight: 600;
  vertical-align: top;
}

.cum-cell {
  color: var(--ink-2);
  font-weight: 500;
}

.risk-cell {
  min-width: 104px;
}

.rule-matrix tbody tr:hover td {
  background: var(--surface-2);
}

.rule-matrix tbody tr:hover .rain-cell {
  background: var(--surface-2);
}
</style>
