<script setup lang="ts">
const route = useRoute()

const navItems = [
  { to: '/', label: 'Advisor' },
  { to: '/fis', label: 'How it works' },
  { to: '/backtest', label: 'Historical check' },
]

function isActive(to: string): boolean {
  return to === '/' ? route.path === '/' : route.path.startsWith(to)
}
</script>

<template>
  <div class="app-shell">
    <a class="skip-link" href="#main-content">Skip to content</a>

    <header class="site-header">
      <div class="container header-inner">
        <NuxtLink to="/" class="brand" aria-label="MyFloodGuard home">
          <svg
            class="brand-mark"
            viewBox="0 0 26 26"
            width="26"
            height="26"
            aria-hidden="true"
          >
            <rect x="1" y="1" width="24" height="24" rx="4" fill="#0e4c5c" />
            <path
              d="M5 10.5c2.7-1.8 5.3-1.8 8 0s5.3 1.8 8 0"
              fill="none"
              stroke="#ffffff"
              stroke-width="1.6"
              stroke-linecap="round"
            />
            <path
              d="M5 15.5c2.7-1.8 5.3-1.8 8 0s5.3 1.8 8 0"
              fill="none"
              stroke="#ffffff"
              stroke-width="1.6"
              stroke-linecap="round"
              opacity="0.65"
            />
            <path
              d="M5 20.5c2.7-1.8 5.3-1.8 8 0s5.3 1.8 8 0"
              fill="none"
              stroke="#ffffff"
              stroke-width="1.6"
              stroke-linecap="round"
              opacity="0.35"
            />
          </svg>
          <span class="brand-text">
            <strong>MyFloodGuard</strong>
            <small>Urban flash flood risk advisor</small>
          </span>
        </NuxtLink>

        <nav class="site-nav" aria-label="Primary">
          <NuxtLink
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            class="nav-link"
            :class="{ active: isActive(item.to) }"
            :aria-current="isActive(item.to) ? 'page' : undefined"
          >
            {{ item.label }}
          </NuxtLink>
        </nav>
      </div>
    </header>

    <main id="main-content" class="site-main">
      <slot />
    </main>

    <footer class="site-footer">
      <div class="container footer-inner">
        <p>MyFloodGuard · WID3007 Fuzzy Logic group project</p>
        <p>Advisory model only. Follow official JPS and MKN advisories.</p>
      </div>
    </footer>
  </div>
</template>
