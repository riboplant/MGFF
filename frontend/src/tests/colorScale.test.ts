import { describe, it, expect } from 'vitest'
import { getFlowColor, FLOW_COLORS } from '../utils/colorScale'

describe('getFlowColor', () => {
  it('returns the correct color for FDI', () => {
    expect(getFlowColor('FDI')).toBe('#3a86ff')
  })

  it('returns the correct color for REMITTANCES', () => {
    expect(getFlowColor('REMITTANCES')).toBe('#8338ec')
  })

  it('returns the correct color for TRADE_EXPORT', () => {
    expect(getFlowColor('TRADE_EXPORT')).toBe('#06d6a0')
  })

  it('returns the correct color for TRADE_IMPORT', () => {
    expect(getFlowColor('TRADE_IMPORT')).toBe('#ff6b00')
  })

  it('returns the correct color for DEBT', () => {
    expect(getFlowColor('DEBT')).toBe('#ff006e')
  })

  it('FLOW_COLORS has all 5 flow types', () => {
    expect(Object.keys(FLOW_COLORS)).toHaveLength(5)
  })
})
