import { useMemo, useRef, useEffect } from 'react'
import Globe from 'globe.gl'
import type { Country } from '../../types'
import { useGlobeStore } from '../../store/globeStore'
import { useFlows } from '../../hooks/useFlows'
import { buildArcData, type ArcDatum } from './arcConfig'
import { clampArcs, arcAltitudeForValue, arcAltitudeForDistance } from '../../utils/geoUtils'
import { getFlowColor } from '../../utils/colorScale'

interface Props {
  countries: Country[]
}

export function GlobeView({ countries }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const globeRef = useRef<any>(null)
  const { setSelectedCountry } = useGlobeStore()
  const { data } = useFlows()

  const arcData = useMemo(() => {
    if (!data?.flows) return []
    return buildArcData(clampArcs(data.flows), countries)
  }, [data, countries])

  useEffect(() => {
    if (!containerRef.current) return
    const container = containerRef.current

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const globe = new (Globe as any)(container)
    globeRef.current = globe

    globe
      .backgroundColor('#0a0a0f')
      .globeImageUrl('//unpkg.com/three-globe/example/img/earth-night.jpg')
      .atmosphereColor('#3a86ff')
      .atmosphereAltitude(0.15)
      .width(container.clientWidth)
      .height(container.clientHeight)
      // Points
      .pointsData(countries)
      .pointLat((d: object) => (d as Country).lat)
      .pointLng((d: object) => (d as Country).lon)
      .pointColor(() => '#ffffff')
      .pointAltitude(0.01)
      .pointRadius(0.4)
      .onPointClick((d: object) => setSelectedCountry((d as Country).iso3))
      // Arcs
      .arcStartLat((d: object) => (d as ArcDatum).startLat)
      .arcStartLng((d: object) => (d as ArcDatum).startLng)
      .arcEndLat((d: object) => (d as ArcDatum).endLat)
      .arcEndLng((d: object) => (d as ArcDatum).endLng)
      .arcColor((d: object) => getFlowColor((d as ArcDatum).flow.flow_type))
      .arcAltitude((d: object) => arcAltitudeForDistance(
        (d as ArcDatum).startLat, (d as ArcDatum).startLng,
        (d as ArcDatum).endLat, (d as ArcDatum).endLng,
      ))
      .arcStroke((d: object) => arcAltitudeForValue((d as ArcDatum).flow.value_usd))
      .arcDashLength(0.4)
      .arcDashGap(0.2)
      .arcDashAnimateTime(2000)

    const onResize = () => {
      globe.width(container.clientWidth).height(container.clientHeight)
    }
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      globe._destructor?.()
    }
  }, [setSelectedCountry])

  useEffect(() => {
    globeRef.current?.arcsData(arcData)
  }, [arcData])

  useEffect(() => {
    globeRef.current?.pointsData(countries)
  }, [countries])

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%', background: '#0a0a0f' }}
    />
  )
}
