import type { InputValues, MetaResponse } from '~/types/api'

/** Shared `/api/meta` store: fetched once, reused by every page. */
export function useFisMeta() {
  const meta = useState<MetaResponse | null>('fis-meta', () => null)
  const pending = useState<boolean>('fis-meta-pending', () => false)
  const error = useState<string | null>('fis-meta-error', () => null)
  const { apiFetch } = useApi()

  async function load(force = false): Promise<MetaResponse | null> {
    if (meta.value && !force) return meta.value
    pending.value = true
    error.value = null
    try {
      meta.value = await apiFetch<MetaResponse>('/api/meta')
      return meta.value
    } catch (err) {
      error.value = parseApiError(err).message
      return null
    } finally {
      pending.value = false
    }
  }

  return { meta, pending, error, load }
}

/** Inputs shared between the Advisor and the FIS explorer. */
export function useSharedInputs() {
  return useState<InputValues>('advisor-inputs', () => ({
    rainfall_intensity: 20,
    cumulative_rain: 60,
    water_level: 95,
  }))
}
