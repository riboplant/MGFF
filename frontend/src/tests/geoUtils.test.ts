import { describe, it, expect } from 'vitest'
import { arcAltitudeForValue, clampArcs } from '../utils/geoUtils'
import type { Flow } from '../types'

const makeFlow = (value_usd: number, i: number): Flow => ({
  flow_id: `f${i}`,
  source_country: 'USA',
  target_country: 'ARG',
  year: 2022,
  value_usd,
  flow_type: 'FDI',
})

describe('arcAltitudeForValue', () => {
  it('returns a positive number for value >= 10', () => {
    expect(arcAltitudeForValue(100)).toBeGreaterThan(0)
  })

  it('is safe for minimum value (10)', () => {
    expect(arcAltitudeForValue(10)).toBeGreaterThan(0)
  })

  it('larger values produce larger strokes', () => {
    expect(arcAltitudeForValue(10000)).toBeGreaterThan(arcAltitudeForValue(100))
  })
})

describe('clampArcs', () => {
  it('returns all flows when <= 500', () => {
    const flows = Array.from({ length: 10 }, (_, i) => makeFlow(100, i))
    expect(clampArcs(flows).length).toBe(10)
  })

  it('returns top 500 by value_usd when > 500', () => {
    const flows = Array.from({ length: 600 }, (_, i) => makeFlow(600 - i, i))
    const result = clampArcs(flows)
    expect(result.length).toBe(500)
    expect(result[0].value_usd).toBe(600)
    expect(result[499].value_usd).toBe(101)
  })
})
