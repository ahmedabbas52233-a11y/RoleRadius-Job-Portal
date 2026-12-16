import { describe, expect, it, vi } from 'vitest'
import { fetchAllPages } from './api'

const pages = (total, size) => (params) => {
  const start = (params.page - 1) * size
  const results = Array.from({ length: Math.max(0, Math.min(size, total - start)) }, (_, i) => start + i)
  return Promise.resolve({ data: { results, next: start + size < total ? 'next' : null } })
}

describe('fetchAllPages', () => {
  it('collects every page, not just the first', async () => {
    const rows = await fetchAllPages(pages(23, 10))
    expect(rows).toHaveLength(23)
    expect(rows.at(-1)).toBe(22)
  })

  it('passes filters through and asks for large pages', async () => {
    const request = vi.fn(pages(3, 100))
    await fetchAllPages(request, { status: 'pending' })
    expect(request).toHaveBeenCalledWith({ status: 'pending', page: 1, page_size: 100 })
  })

  it('returns a plain array response as-is', async () => {
    expect(await fetchAllPages(() => Promise.resolve({ data: [1, 2] }))).toEqual([1, 2])
  })
})
