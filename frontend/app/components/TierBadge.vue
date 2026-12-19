<script setup lang="ts">
import type { TierCode } from '~/types/api'

const props = withDefaults(
  defineProps<{
    tier: TierCode | string
    size?: 'sm' | 'md' | 'lg'
  }>(),
  { size: 'md' },
)

const style = computed(() => tierStyle(props.tier))
</script>

<template>
  <span
    class="tier-badge"
    :class="`size-${size}`"
    :style="{ backgroundColor: style.soft, color: style.ink }"
  >
    <span
      class="tier-mark"
      :style="{ backgroundColor: style.color }"
      aria-hidden="true"
    />
    {{ tier }}
  </span>
</template>

<style scoped>
.tier-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border-radius: 3px;
  font-weight: 600;
  letter-spacing: 0.02em;
  line-height: 1.2;
  white-space: nowrap;
}

.tier-mark {
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 2px;
}

.size-sm {
  padding: 3px 7px;
  font-size: 11px;
}

.size-md {
  padding: 4px 9px;
  font-size: 12px;
}

.size-lg {
  padding: 6px 11px;
  font-size: 14px;
}

.size-lg .tier-mark {
  width: 9px;
  height: 9px;
}
</style>
