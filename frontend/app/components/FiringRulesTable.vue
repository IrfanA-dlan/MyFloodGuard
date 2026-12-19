<script setup lang="ts">
import type { FiringRule } from '~/types/api'

const props = withDefaults(
  defineProps<{
    rules: FiringRule[]
    limit?: number
  }>(),
  { limit: 8 },
)

const activeRules = computed(() =>
  props.rules
    .filter((rule) => rule.firing_strength > 0)
    .sort((a, b) => b.firing_strength - a.firing_strength),
)

const visibleRules = computed(() => activeRules.value.slice(0, props.limit))
const hiddenCount = computed(() =>
  Math.max(activeRules.value.length - visibleRules.value.length, 0),
)
</script>

<template>
  <div class="firing-rules">
    <div class="firing-head">
      <h3 class="block-title">Fired rules</h3>
      <span v-if="activeRules.length" class="firing-count mono">
        {{ activeRules.length }} active · top {{ visibleRules.length }} by strength
      </span>
    </div>

    <p v-if="!activeRules.length" class="muted empty">
      No rules fire for these inputs.
    </p>

    <template v-else>
      <div class="table-wrap">
        <table class="data-table firing-table">
          <thead>
            <tr>
              <th scope="col">Rule</th>
              <th scope="col">If rainfall · 3-hour rainfall · water level</th>
              <th scope="col" class="col-strength">Strength</th>
              <th scope="col">Then risk</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="rule in visibleRules" :key="rule.id" :title="rule.label">
              <td class="mono rule-id">{{ rule.id }}</td>
              <td class="rule-terms">
                {{ formatTerm(rule.rainfall) }} · {{ formatTerm(rule.cumulative) }} ·
                {{ formatTerm(rule.water) }}
              </td>
              <td class="col-strength">
                <div class="strength-cell">
                  <div class="strength-track">
                    <div
                      class="strength-fill"
                      :style="{
                        width: `${Math.max(rule.firing_strength * 100, 2)}%`,
                      }"
                    />
                  </div>
                  <span class="strength-value mono">
                    {{ rule.firing_strength.toFixed(2) }}
                  </span>
                </div>
              </td>
              <td>
                <span class="risk-chip" :style="riskTermBadge(rule.risk)">
                  {{ formatTerm(rule.risk) }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="hiddenCount > 0" class="more muted">
        + {{ hiddenCount }} more active rule{{ hiddenCount === 1 ? '' : 's' }} not
        shown
      </p>
    </template>
  </div>
</template>

<style scoped>
.firing-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-bottom: 8px;
}

.firing-head .block-title {
  margin-bottom: 0;
}

.firing-count {
  color: var(--muted);
  font-size: 10.5px;
}

.rule-id {
  color: var(--muted) !important;
  font-size: 11.5px;
  white-space: nowrap;
}

.rule-terms {
  color: var(--ink-2);
  white-space: nowrap;
}

.col-strength {
  width: 150px;
}

.strength-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.strength-track {
  flex: 1;
  height: 5px;
  overflow: hidden;
  border-radius: 2px;
  background: var(--surface-3);
}

.strength-fill {
  height: 100%;
  border-radius: 2px;
  background: var(--accent);
  transition: width 0.2s ease;
}

.strength-value {
  width: 30px;
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 500;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.more {
  margin-top: 8px;
  font-size: 12px;
}

.empty {
  font-size: 13px;
}

@media (max-width: 680px) {
  .firing-table,
  .firing-table tbody {
    display: block;
  }

  .firing-table thead {
    display: none;
  }

  .firing-table tr {
    display: grid;
    grid-template-areas:
      'id terms risk'
      '. strength strength';
    grid-template-columns: auto minmax(0, 1fr) auto;
    align-items: center;
    column-gap: 8px;
    row-gap: 6px;
    padding: 9px 12px;
    border-bottom: 1px solid var(--rule);
  }

  .firing-table tbody tr:last-child {
    border-bottom: 0;
  }

  .firing-table td {
    display: block;
    padding: 0;
    border: 0;
  }

  .firing-table .rule-id {
    grid-area: id;
  }

  .firing-table .rule-terms {
    grid-area: terms;
    font-size: 12.5px;
    line-height: 1.35;
    white-space: normal;
  }

  .firing-table .col-strength {
    grid-area: strength;
    width: auto;
  }

  .firing-table td:last-child {
    grid-area: risk;
  }
}
</style>
