<script setup lang="ts">
import type { TierMeta } from '~/types/api'

const props = defineProps<{
  score: number
  tiers: TierMeta[]
}>()

const orderedTiers = computed(() =>
  [...props.tiers].sort((a, b) => a.lower_bound - b.lower_bound),
)

const scaleMax = computed(() => {
  const last = orderedTiers.value[orderedTiers.value.length - 1]
  return last && last.upper_bound > 0 ? last.upper_bound : 100
})

const position = computed(() => {
  const clamped = Math.min(scaleMax.value, Math.max(0, props.score))
  return `${(clamped / scaleMax.value) * 100}%`
})

function bandWidth(tier: TierMeta): string {
  return `${((tier.upper_bound - tier.lower_bound) / scaleMax.value) * 100}%`
}

const ariaLabel = computed(() => {
  const bands = orderedTiers.value
    .map(
      (tier) =>
        `${tier.code} ${formatNumber(tier.lower_bound)} to ${formatNumber(tier.upper_bound)}`,
    )
    .join(', ')
  return `Risk score ${formatScore(props.score)} out of ${formatNumber(scaleMax.value)}. Bands: ${bands}.`
})
</script>

<template>
  <div class="tier-scale" role="img" :aria-label="ariaLabel">
    <div class="scale-track" aria-hidden="true">
      <div class="scale-bands">
        <span
          v-for="tier in orderedTiers"
          :key="tier.code"
          class="scale-band"
          :style="{
            width: bandWidth(tier),
            backgroundColor: tierStyle(tier.code).color,
          }"
        />
      </div>
      <span class="scale-marker" :style="{ left: position }" />
    </div>
    <div class="scale-labels" aria-hidden="true">
      <div
        v-for="tier in orderedTiers"
        :key="tier.code"
        class="scale-label"
        :style="{ width: bandWidth(tier) }"
      >
        <span class="scale-code">{{ tier.code }}</span>
        <span class="scale-range">
          {{ formatNumber(tier.lower_bound) }}–{{ formatNumber(tier.upper_bound) }}
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tier-scale {
  padding-top: 18px;
  container-type: inline-size;
}

.scale-track {
  position: relative;
  height: 10px;
}

.scale-bands {
  display: flex;
  height: 100%;
  overflow: hidden;
  border-radius: 2px;
}

.scale-band {
  flex: none;
  height: 100%;
}

.scale-marker {
  position: absolute;
  top: -6px;
  bottom: -6px;
  width: 2px;
  margin-left: -1px;
  border-radius: 1px;
  background: var(--ink);
}

.scale-marker::before {
  position: absolute;
  top: -5px;
  left: 50%;
  width: 10px;
  height: 10px;
  margin-left: -5px;
  border: 2px solid var(--ink);
  border-radius: 50%;
  background: var(--surface);
  box-sizing: border-box;
  content: '';
}

.scale-labels {
  display: flex;
  margin-top: 9px;
}

.scale-label {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0 5px;
  min-width: 0;
  white-space: nowrap;
}

.scale-code {
  color: var(--ink-2);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.scale-range {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

@container (max-width: 520px) {
  .scale-range {
    display: none;
  }
}

@container (max-width: 380px) {
  .scale-labels {
    gap: 2px;
  }

  .scale-label {
    flex: 1 1 0;
    width: auto !important;
    flex-wrap: nowrap;
  }

  .scale-code {
    font-size: 9px;
    letter-spacing: 0.02em;
  }
}
</style>
