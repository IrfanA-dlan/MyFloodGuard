<script setup lang="ts">
import type { EvaluationResult, TierMeta } from '~/types/api'

const props = withDefaults(
  defineProps<{
    result: EvaluationResult
    tiers?: TierMeta[]
    scale?: boolean
    compact?: boolean
    pending?: boolean
  }>(),
  {
    tiers: () => [],
    scale: false,
    compact: false,
    pending: false,
  },
)

const tierMeta = computed(
  () => props.tiers.find((tier) => tier.code === props.result.tier) ?? null,
)
</script>

<template>
  <div class="result-summary" :class="{ 'is-compact': compact }">
    <div class="result-head">
      <div class="score-block">
        <span class="score-caption">Risk score</span>
        <div class="score-line">
          <span class="score-value">{{ formatScore(result.score) }}</span>
          <span class="score-max">/ 100</span>
        </div>
      </div>
      <div class="tier-block">
        <div class="tier-line">
          <TierBadge :tier="result.tier" :size="compact ? 'md' : 'lg'" />
          <span v-if="pending" class="updating">
            <span class="spinner" aria-hidden="true" />
            Updating
          </span>
        </div>
        <span v-if="tierMeta && !compact" class="tier-range-note">
          Tier band {{ formatNumber(tierMeta.lower_bound) }}–{{
            formatNumber(tierMeta.upper_bound)
          }}
        </span>
      </div>
    </div>

    <TierScale v-if="scale && tiers.length" :score="result.score" :tiers="tiers" />

    <div
      class="advisory-block"
      :style="{ borderLeftColor: tierStyle(result.tier).color }"
    >
      <span class="advisory-label">Advisory</span>
      <p class="advisory-text">{{ result.advisory }}</p>
    </div>
  </div>
</template>

<style scoped>
.result-summary {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.result-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px 24px;
}

.score-caption {
  display: block;
  margin-bottom: 2px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.score-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.score-value {
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: clamp(2.4rem, 4.2vw, 3.2rem);
  font-weight: 500;
  line-height: 1;
  letter-spacing: -0.04em;
  font-variant-numeric: tabular-nums;
}

.score-max {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 12.5px;
}

.tier-block {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6px;
}

.tier-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}

.tier-range-note {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 11px;
}

.advisory-block {
  padding: 2px 0 2px 14px;
  border-left: 3px solid var(--rule-strong);
}

.advisory-label {
  display: block;
  margin-bottom: 4px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.advisory-text {
  color: var(--ink);
  font-size: 16px;
  font-weight: 500;
  line-height: 1.5;
}

.is-compact {
  gap: 14px;
}

.is-compact .score-value {
  font-size: 2rem;
  letter-spacing: -0.03em;
}

.is-compact .advisory-text {
  font-size: 14px;
}

@media (max-width: 560px) {
  .tier-block {
    align-items: flex-start;
  }

  .tier-line {
    justify-content: flex-start;
  }
}
</style>
