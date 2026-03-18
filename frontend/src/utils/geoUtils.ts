import type { Flow } from '../types'

export function arcAltitudeForValue(value_usd: number): number {
  return Math.log(Math.max(value_usd, 10)) / 10
}

export function arcAltitudeForDistance(
  lat1: number, lng1: number,
  lat2: number, lng2: number,
): number {
  const toRad = (d: number) => d * Math.PI / 180
  const dLat = toRad(lat2 - lat1)
  const dLng = toRad(lng2 - lng1)
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2
  const angularDist = 2 * Math.asin(Math.sqrt(a)) // 0 to π
  return 0.1 + 0.5 * (angularDist / Math.PI)
}

export function clampArcs(flows: Flow[], max = 500): Flow[] {
  if (flows.length <= max) return flows
  return [...flows].sort((a, b) => b.value_usd - a.value_usd).slice(0, max)
}
