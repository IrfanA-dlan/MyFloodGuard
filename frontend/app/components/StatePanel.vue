<script setup lang="ts">
withDefaults(
  defineProps<{
    loading?: boolean
    tone?: 'neutral' | 'error'
    title?: string
  }>(),
  {
    loading: false,
    tone: 'neutral',
    title: undefined,
  },
)
</script>

<template>
  <div
    class="state-panel"
    :class="`tone-${tone}`"
    :role="tone === 'error' ? 'alert' : undefined"
  >
    <span v-if="loading" class="spinner" aria-hidden="true" />
    <div class="state-copy">
      <p v-if="title" class="state-title">{{ title }}</p>
      <div class="state-body"><slot /></div>
    </div>
    <div v-if="$slots.actions" class="state-actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<style scoped>
.state-panel {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px 18px;
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--ink-2);
}

.state-panel .spinner {
  margin-top: 2px;
}

.state-copy {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.state-title {
  color: var(--ink);
  font-size: 14px;
  font-weight: 600;
}

.state-body {
  color: var(--muted);
  font-size: 13.5px;
  line-height: 1.5;
}

.state-body :deep(p + p) {
  margin-top: 6px;
}

.tone-error {
  border-color: #e3b8b1;
  background: var(--danger-soft);
}

.tone-error .state-title,
.tone-error .state-body {
  color: #6f1c15;
}

.state-actions {
  display: flex;
  flex: none;
  align-items: center;
  gap: 8px;
}

@media (max-width: 560px) {
  .state-panel {
    flex-wrap: wrap;
  }

  .state-actions {
    flex-basis: 100%;
  }
}
</style>
