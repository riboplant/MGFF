import type { FlowType } from '../types'

export const COLORS = {
  bg: '#0a0a0f',
  surface: '#12121a',
  border: '#1e1e2e',
  textPrimary: '#e2e8f0',
  textSecondary: '#64748b',
  accent: '#3a86ff',
} as const

export const FLOW_LABEL: Record<FlowType, string> = {
  FDI: 'Inversión Extranjera',
  REMITTANCES: 'Remesas',
  TRADE_EXPORT: 'Exportaciones',
  TRADE_IMPORT: 'Importaciones',
  DEBT: 'Deuda Soberana',
}
