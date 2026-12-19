import type { ApiFieldIssue } from '~/types/api'

export interface ParsedApiError {
  message: string
  fields: Record<string, string>
}

/**
 * Normalise errors from `$fetch` / FastAPI into a message plus field-level
 * messages (`detail: [{ field, message }]` from the backend).
 */
export function parseApiError(error: unknown): ParsedApiError {
  const fields: Record<string, string> = {}
  let message =
    'Could not reach the MyFloodGuard API. Check that the backend is running.'

  const raw = error as {
    data?: unknown
    status?: unknown
    statusCode?: unknown
    message?: unknown
  } | null
  const data = raw?.data as { detail?: unknown } | undefined
  const detail = data?.detail
  const hasResponse =
    typeof raw?.status === 'number' ||
    typeof raw?.statusCode === 'number' ||
    data !== undefined

  if (typeof detail === 'string' && detail.trim()) {
    message = detail
  } else if (Array.isArray(detail)) {
    const issues = detail.filter(
      (item): item is ApiFieldIssue =>
        !!item &&
        typeof (item as ApiFieldIssue).field === 'string' &&
        typeof (item as ApiFieldIssue).message === 'string',
    )
    if (issues.length) {
      message = issues[0]!.message
      for (const issue of issues) {
        if (!fields[issue.field]) fields[issue.field] = issue.message
      }
    }
  } else if (hasResponse && error instanceof Error && error.message) {
    // Non-JSON HTTP errors keep the server's message; transport failures use
    // the plain-language default above.
    message = error.message
  }

  return { message, fields }
}

/** True when at least one field-level error was returned. */
export function hasFieldErrors(parsed: ParsedApiError): boolean {
  return Object.keys(parsed.fields).length > 0
}

/**
 * Make a field-level validation message readable in the UI: strip a leading
 * snake_case field key and prefix the human label from the API metadata.
 * Example: ("rainfall_intensity must be ...", "rainfall_intensity",
 * "Rainfall intensity") -> "Rainfall intensity: must be ...".
 */
export function formatFieldError(
  message: string,
  field: string,
  label?: string,
): string {
  const displayLabel = label?.trim() || field.replace(/_/g, ' ')
  const trimmed = message.trim()
  const prefix = `${field} `
  const body = trimmed.startsWith(prefix) ? trimmed.slice(prefix.length) : trimmed
  return `${displayLabel}: ${body}`
}

export function useApi() {
  const config = useRuntimeConfig()
  const base = String(config.public.apiBase || 'http://localhost:8020').replace(
    /\/+$/,
    '',
  )

  function apiUrl(path: string): string {
    return `${base}${path}`
  }

  async function apiFetch<T>(
    path: string,
    options?: Parameters<typeof $fetch>[1],
  ): Promise<T> {
    return await $fetch<T>(apiUrl(path), options)
  }

  return { apiFetch, apiUrl }
}
