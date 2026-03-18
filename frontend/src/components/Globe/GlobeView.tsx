import { useMemo, useRef, useEffect } from 'react'
import Globe from 'globe.gl'
import type { Country } from '../../types'
import { useGlobeStore } from '../../store/globeStore'
import { useFlows } from '../../hooks/useFlows'
import { MOCK_COUNTRIES } from '../../data/mockCountries'
import { buildArcData, type ArcDatum } from './arcConfig'
import { clampArcs, arcAltitudeForValue, arcAltitudeForDistance } from '../../utils/geoUtils'
import { getFlowColor } from '../../utils/colorScale'

export function GlobeView() {
  const containerRef = useRef<HTMLDivElement>(null)
  const globeRef = useRef<ReturnType<typeof Globe> | null>(null)
  const { setSelectedCountry } = useGlobeStore()
  const { data } = useFlows()

  const arcData = useMemo(() => {
    if (!data?.flows) return []
    return buildArcData(clampArcs(data.flows), MOCK_COUNTRIES)
  }, [data])

  useEffect(() => {
    if (!containerRef.current) return
    const container = containerRef.current

    const globe = Globe()(container)
    globeRef.current = globe

    globe
      .backgroundColor('#0a0a0f')
      .globeImageUrl('//unpkg.com/three-globe/example/img/earth-night.jpg')
      .atmosphereColor('#3a86ff')
      .atmosphereAltitude(0.15)
      .width(container.clientWidth)
      .height(container.clientHeight)
      // Points
      .pointsData(MOCK_COUNTRIES)
      .pointLat((d) => (d as Country).lat)
      .pointLng((d) => (d as Country).lon)
      .pointColor(() => '#ffffff')
      .pointAltitude(0.01)
      .pointRadius(0.4)
      .onPointClick((d) => setSelectedCountry((d as Country).iso3))
      // Arcs
      .arcStartLat((d) => (d as ArcDatum).startLat)
      .arcStartLng((d) => (d as ArcDatum).startLng)
      .arcEndLat((d) => (d as ArcDatum).endLat)
      .arcEndLng((d) => (d as ArcDatum).endLng)
      .arcColor((d) => getFlowColor((d as ArcDatum).flow.flow_type))
      .arcAltitude((d) => arcAltitudeForDistance(
        (d as ArcDatum).startLat, (d as ArcDatum).startLng,
        (d as ArcDatum).endLat, (d as ArcDatum).endLng,
      ))
      .arcStroke((d) => arcAltitudeForValue((d as ArcDatum).flow.value_usd))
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

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%', background: '#0a0a0f' }}
    />
  )
}
