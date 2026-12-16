import { describe, expect, it } from 'vitest'
import { safeRedirectPath } from './safeRedirect'

describe('safeRedirectPath', () => {
  it.each(['/dashboard', '/jobs/abc', '/jobs?category=Design%20%26%20UX', '/recruiter/post-job'])(
    'allows the on-site path %s', (path) => {
      expect(safeRedirectPath(path)).toBe(path)
    })

  it.each([
    ['protocol-relative URL', '//evil.com'],
    ['backslash trick', '/\\evil.com'],
    ['bare backslash', '\\evil.com'],
    ['full URL', 'https://evil.com/login'],
    ['javascript link', 'javascript:alert(1)'],
    ['tab character', '/\tevil.com'],
    ['space', '/ evil'],
    ['relative path', 'dashboard'],
    ['empty string', ''],
  ])('blocks a %s', (_label, path) => {
    expect(safeRedirectPath(path)).toBeNull()
  })

  it('returns null when there is no ?next= at all', () => {
    expect(safeRedirectPath(null)).toBeNull()
    expect(safeRedirectPath(undefined)).toBeNull()
  })
})
