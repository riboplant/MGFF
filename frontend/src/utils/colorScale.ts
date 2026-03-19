import type { FlowType } from '../types'

export const FLOW_COLORS: Record<FlowType, string> = {
  FDI: '#3a86ff',
  REMITTANCES: '#8338ec',
  TRADE_EXPORT: '#06d6a0',
  TRADE_IMPORT: '#ff6b00',
  DEBT: '#ff006e',
}

export function getFlowColor(flowType: FlowType): string {
  return FLOW_COLORS[flowType]
}
