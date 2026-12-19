// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: false },
  // The dashboard is client-interactive and talks to a separate FastAPI
  // service; an SPA keeps the demo simple and deployable as static files.
  ssr: false,
  css: ['~/assets/css/main.css'],
  vite: {
    optimizeDeps: {
      // Pre-bundle up front so the dev server does not reload the page the
      // first time a chart (or the lazy 3D surface) is opened.
      include: ['echarts', 'echarts-gl'],
    },
  },
  runtimeConfig: {
    public: {
      // Override at runtime with NUXT_PUBLIC_API_BASE (see .env.example).
      apiBase: 'http://localhost:8020',
    },
  },
  app: {
    head: {
      htmlAttrs: { lang: 'en' },
      title: 'MyFloodGuard · Urban Flash Flood Risk Advisor',
      meta: [
        {
          name: 'description',
          content:
            'Fuzzy-logic advisory tool for urban flash-flood risk in Malaysia. Enter rainfall and water-level readings to get a risk score, tier and advice.',
        },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#f3f2ed' },
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' },
        {
          rel: 'preload',
          as: 'font',
          type: 'font/woff2',
          href: '/fonts/ibm-plex-sans-latin-400-normal.woff2',
          crossorigin: 'anonymous',
        },
        {
          rel: 'preload',
          as: 'font',
          type: 'font/woff2',
          href: '/fonts/ibm-plex-sans-latin-500-normal.woff2',
          crossorigin: 'anonymous',
        },
      ],
    },
  },
})
