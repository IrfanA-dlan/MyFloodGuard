<script setup lang="ts">
import type { TierMeta } from '~/types/api'

defineProps<{
  tiers: TierMeta[]
}>()
</script>

<template>
  <ul class="tier-legend" aria-label="Risk tiers">
    <li v-for="tier in tiers" :key="tier.code" class="tier-item">
      <span
        class="tier-swatch"
        :style="{ backgroundColor: tierStyle(tier.code).color }"
        aria-hidden="true"
      />
      <span class="tier-name">{{ tier.code }}</span>
      <span class="tier-range">
        {{ formatNumber(tier.lower_bound) }}–{{ formatNumber(tier.upper_bound) }}
      </span>
    </li>
  </ul>
</template>

<style scoped>
.tier-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 18px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.tier-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  white-space: nowrap;
}

.tier-swatch {
  width: 10px;
  height: 10px;
  border-radius: 2px;
}

.tier-name {
  color: var(--ink-2);
  font-weight: 600;
  letter-spacing: 0.02em;
}

.tier-range {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
</style>
