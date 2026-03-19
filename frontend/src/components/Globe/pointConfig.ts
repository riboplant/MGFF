import type { Country } from '../../types'

export const pointGlobeProps = {
  pointLat: (d: unknown) => (d as Country).lat,
  pointLng: (d: unknown) => (d as Country).lon,
  pointColor: () => '#ffffff',
  pointAltitude: 0.01,
  pointRadius: 0.4,
}
