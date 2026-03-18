declare module 'globe.gl' {
  interface GlobeProps {
    backgroundColor?: string
    globeImageUrl?: string
    atmosphereColor?: string
    atmosphereAltitude?: number
    arcsData?: unknown[]
    arcStartLat?: (d: unknown) => number
    arcStartLng?: (d: unknown) => number
    arcEndLat?: (d: unknown) => number
    arcEndLng?: (d: unknown) => number
    arcColor?: (d: unknown) => string
    arcAltitude?: number
    arcStroke?: (d: unknown) => number
    arcDashLength?: number
    arcDashGap?: number
    arcDashAnimateTime?: number
    pointsData?: unknown[]
    pointLat?: (d: unknown) => number
    pointLng?: (d: unknown) => number
    pointColor?: (d: unknown) => string
    pointAltitude?: number
    pointRadius?: number
    onPointClick?: (d: unknown) => void
    width?: number
    height?: number
  }

  const Globe: React.FC<GlobeProps>
  export default Globe
}
