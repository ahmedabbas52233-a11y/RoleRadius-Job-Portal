/**
 * Only allow a post-login redirect to a page on this site.
 *
 * Accepts "/dashboard" or "/jobs/abc?x=1". Rejects anything that a browser
 * could treat as another site: "//evil.com", "/\evil.com", full URLs,
 * "javascript:" links and paths containing spaces or control characters
 * (open-redirect protection). Returns null when the value is unsafe.
 */
export function safeRedirectPath(value) {
  if (typeof value !== 'string') return null
  return /^\/(?![/\\])[^\s\\]*$/.test(value) ? value : null
}
