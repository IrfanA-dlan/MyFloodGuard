<script setup lang="ts">
defineProps<{
  title: string
  lead?: string
  meta?: { label: string; value: string }[]
}>()
</script>

<template>
  <header class="page-head">
    <div class="page-head-row">
      <div class="page-head-copy">
        <h1>{{ title }}</h1>
        <p v-if="lead" class="page-lead">{{ lead }}</p>
      </div>
      <ul v-if="meta?.length" class="page-meta" aria-label="Model summary">
        <li v-for="item in meta" :key="item.label">
          <span class="meta-label">{{ item.label }}</span>
          <span class="meta-value">{{ item.value }}</span>
        </li>
      </ul>
    </div>
    <div v-if="$slots.default" class="page-head-extra">
      <slot />
    </div>
  </header>
</template>
