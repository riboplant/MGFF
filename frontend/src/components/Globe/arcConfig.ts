import type { Flow, Country } from '../../types'
import { getFlowColor } from '../../utils/colorScale'
import { arcAltitudeForValue } from '../../utils/geoUtils'

export interface ArcDatum {
  flow: Flow
  startLat: number
  startLng: number
  endLat: number
  endLng: number
}

export function buildArcData(
  flows: Flow[],
  countries: Country[],
): ArcDatum[] {
  const countryMap = new Map(countries.map((c) => [c.iso3, c]))
  const arcs: ArcDatum[] = []
  for (const flow of flows) {
    const src = countryMap.get(flow.source_country)
    const tgt = countryMap.get(flow.target_country)
    if (!src || !tgt) continue
    arcs.push({
      flow,
      startLat: src.lat,
      startLng: src.lon,
      endLat: tgt.lat,
      endLng: tgt.lon,
    })
  }
  return arcs
}

export const arcGlobeProps = {
  arcStartLat: (d: unknown) => (d as ArcDatum).startLat,
  arcStartLng: (d: unknown) => (d as ArcDatum).startLng,
  arcEndLat: (d: unknown) => (d as ArcDatum).endLat,
  arcEndLng: (d: unknown) => (d as ArcDatum).endLng,
  arcColor: (d: unknown) => getFlowColor((d as ArcDatum).flow.flow_type),
  arcAltitude: 0.3,
  arcStroke: (d: unknown) => arcAltitudeForValue((d as ArcDatum).flow.value_usd),
  arcDashLength: 0.4,
  arcDashGap: 0.2,
  arcDashAnimateTime: 2000,
}
