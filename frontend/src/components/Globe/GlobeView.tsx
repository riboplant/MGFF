import { useMemo, useRef, useEffect } from 'react'
import Globe from 'globe.gl'
import type { Country } from '../../types'
import { useFiltersStore } from '../../store/filtersStore'
import { useGlobeStore } from '../../store/globeStore'
import { MOCK_FLOWS, MOCK_COUNTRIES } from '../../data/mockFlows'
import { buildArcData, arcGlobeProps } from './arcConfig'
import { pointGlobeProps } from './pointConfig'
import { clampArcs } from '../../utils/geoUtils'

export function GlobeView() {
  const containerRef = useRef<HTMLDivElement>(null)
  const globeRef = useRef<ReturnType<typeof Globe> | null>(null)

  const { flowType, year } = useFiltersStore()
  const { setSelectedCountry } = useGlobeStore()

  // Filter flows by current year and flow type
  const filteredFlows = useMemo(
    () =>
      clampArcs(
        MOCK_FLOWS.filter(
          (f) => f.year === year && f.flow_type === flowType,
        ),
      ),
    [year, flowType],
  )

  const arcData = useMemo(
    () => buildArcData(filteredFlows, MOCK_COUNTRIES),
    [filteredFlows],
  )

  useEffect(() => {
    if (!containerRef.current) return

    const globe = Globe()(containerRef.current)
    globeRef.current = globe

    globe
      .backgroundColor('#0a0a0f')
      .globeImageUrl('//unpkg.com/three-globe/example/img/earth-night.jpg')
      .atmosphereColor('#3a86ff')
      .atmosphereAltitude(0.15)
      .pointsData(MOCK_COUNTRIES)
      .onPointClick((d) => setSelectedCountry((d as Country).iso3))

    Object.assign(globe, pointGlobeProps)
    Object.assign(globe, arcGlobeProps)

    return () => {
      globe._destructor?.()
    }
  }, [setSelectedCountry])

  // Update arcs reactively
  useEffect(() => {
    globeRef.current?.arcsData(arcData)
  }, [arcData])

  return (
    <div
      ref={containerRef}
      className="w-full h-full"
      style={{ background: '#0a0a0f' }}
    />
  )
}
