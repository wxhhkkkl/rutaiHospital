/**
 * Display-side masking helpers.
 * Note: the backend is the single source of truth for masking (FR-017 / research §7).
 * These helpers are used only for locally-generated previews / tests.
 */
export function mask(value: string | null | undefined, keepHead = 3, keepTail = 4): string | null {
  if (!value) return value
  if (value.length <= keepHead + keepTail) return '*'.repeat(value.length)
  return value.slice(0, keepHead) + '*'.repeat(value.length - keepHead - keepTail) + value.slice(-keepTail)
}
