import { describe, it, expect } from 'vitest'
import { cn, formatDate, formatRelativeTime, truncate } from '../lib/utils'

describe('Frontend utility functions', () => {
  it('cn should merge class names correctly', () => {
    expect(cn('bg-red-500', 'text-white')).toContain('bg-red-500')
    expect(cn('p-4', false && 'hidden', 'm-2')).toBe('p-4 m-2')
  })

  it('formatDate should format valid ISO date strings', () => {
    expect(formatDate(null)).toBe('--')
    expect(formatDate(undefined)).toBe('--')
    expect(formatDate('2026-11-18T10:00:00Z')).toContain('2026')
  })

  it('formatRelativeTime should return relative strings', () => {
    expect(formatRelativeTime(null)).toBe('--')
    const now = new Date().toISOString()
    expect(formatRelativeTime(now)).toBe('Just now')
  })

  it('truncate should truncate strings longer than limit', () => {
    expect(truncate('Hello world', 5)).toBe('Hello...')
    expect(truncate('Short', 10)).toBe('Short')
  })
})
