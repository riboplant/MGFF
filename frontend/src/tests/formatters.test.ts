import { describe, it, expect } from 'vitest'
import { formatUSD, formatMillions, formatYear } from '../utils/formatters'

describe('formatUSD', () => {
  it('formats millions correctly', () => {
    expect(formatUSD(1250.5)).toBe('USD 1.251M')
  })

  it('formats billions (>=10000M) with B suffix', () => {
    expect(formatUSD(48000)).toBe('USD 48.0B')
  })

  it('formats small values without suffix', () => {
    expect(formatUSD(10)).toBe('USD 10M')
  })
})

describe('formatMillions', () => {
  it('returns integer string for whole numbers', () => {
    expect(formatMillions(100)).toBe('100')
  })

  it('returns one decimal for non-whole', () => {
    expect(formatMillions(100.5)).toBe('100.5')
  })
})

describe('formatYear', () => {
  it('returns year as string', () => {
    expect(formatYear(2022)).toBe('2022')
  })
})
