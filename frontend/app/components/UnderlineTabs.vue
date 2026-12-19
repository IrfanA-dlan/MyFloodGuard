<script setup lang="ts">
import type { ComponentPublicInstance } from 'vue'

const props = withDefaults(
  defineProps<{
    modelValue: string
    items: { value: string; label: string }[]
    label: string
    controls?: string
    size?: 'md' | 'sm'
    as?: 'tablist' | 'group'
  }>(),
  {
    controls: undefined,
    size: 'md',
    as: 'tablist',
  },
)

const emit = defineEmits<{
  (event: 'update:modelValue', value: string): void
}>()

const tabRefs = ref<HTMLButtonElement[]>([])

function setTabRef(el: Element | ComponentPublicInstance | null, index: number) {
  if (el instanceof HTMLButtonElement) tabRefs.value[index] = el
}

function select(value: string) {
  if (value !== props.modelValue) emit('update:modelValue', value)
}

function onKeydown(event: KeyboardEvent, index: number) {
  if (props.as !== 'tablist') return
  const { key } = event
  if (key !== 'ArrowRight' && key !== 'ArrowLeft' && key !== 'Home' && key !== 'End') {
    return
  }
  event.preventDefault()
  const count = props.items.length
  let next = index
  if (key === 'ArrowRight') next = (index + 1) % count
  else if (key === 'ArrowLeft') next = (index - 1 + count) % count
  else if (key === 'Home') next = 0
  else next = count - 1
  const item = props.items[next]
  if (!item) return
  select(item.value)
  nextTick(() => tabRefs.value[next]?.focus())
}
</script>

<template>
  <div
    class="tabs"
    :class="[`tabs-${size}`, { 'tabs-group': as === 'group' }]"
    :role="as === 'tablist' ? 'tablist' : 'group'"
    :aria-label="label"
  >
    <button
      v-for="(item, index) in items"
      :key="item.value"
      :ref="(el) => setTabRef(el, index)"
      type="button"
      class="tab"
      :role="as === 'tablist' ? 'tab' : undefined"
      :aria-selected="as === 'tablist' ? item.value === modelValue : undefined"
      :aria-pressed="as === 'group' ? item.value === modelValue : undefined"
      :aria-controls="as === 'tablist' ? controls : undefined"
      :tabindex="as === 'tablist' ? (item.value === modelValue ? 0 : -1) : undefined"
      @click="select(item.value)"
      @keydown="onKeydown($event, index)"
    >
      {{ item.label }}
    </button>
  </div>
</template>

<style scoped>
.tabs-group {
  gap: 6px;
  border-bottom: 0;
}

.tabs-group .tab {
  margin: 0;
  padding: 5px 10px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
}

.tabs-group .tab:hover {
  border-color: var(--ink-2);
}

.tabs-group .tab[aria-pressed='true'] {
  border-color: var(--accent);
  background: var(--accent-soft);
  color: var(--accent-strong);
}

.tabs-group .tab:focus-visible {
  border-radius: var(--radius-sm);
  outline-offset: 1px;
}

@media (max-width: 760px) {
  .tabs:not(.tabs-group) .tab {
    padding: 11px 12px;
  }

  .tabs-group .tab {
    padding: 8px 12px;
  }
}
</style>
