import type { Flow } from '../types'

export function arcAltitudeForValue(value_usd: number): number {
  return Math.log(Math.max(value_usd, 10)) / 10
}

export function clampArcs(flows: Flow[], max = 500): Flow[] {
  if (flows.length <= max) return flows
  return [...flows].sort((a, b) => b.value_usd - a.value_usd).slice(0, max)
}
