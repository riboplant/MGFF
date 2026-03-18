import type { Flow, Country } from '../types'

export const MOCK_COUNTRIES: Country[] = [
  { iso3: 'USA', name: 'United States', name_es: 'Estados Unidos', region: 'North America', lat: 38.9, lon: -77.0, flag_emoji: '🇺🇸' },
  { iso3: 'CHN', name: 'China', name_es: 'China', region: 'East Asia', lat: 39.9, lon: 116.4, flag_emoji: '🇨🇳' },
  { iso3: 'DEU', name: 'Germany', name_es: 'Alemania', region: 'Europe', lat: 52.5, lon: 13.4, flag_emoji: '🇩🇪' },
  { iso3: 'GBR', name: 'United Kingdom', name_es: 'Reino Unido', region: 'Europe', lat: 51.5, lon: -0.1, flag_emoji: '🇬🇧' },
  { iso3: 'JPN', name: 'Japan', name_es: 'Japón', region: 'East Asia', lat: 35.7, lon: 139.7, flag_emoji: '🇯🇵' },
  { iso3: 'FRA', name: 'France', name_es: 'Francia', region: 'Europe', lat: 48.9, lon: 2.3, flag_emoji: '🇫🇷' },
  { iso3: 'CAN', name: 'Canada', name_es: 'Canadá', region: 'North America', lat: 45.4, lon: -75.7, flag_emoji: '🇨🇦' },
  { iso3: 'AUS', name: 'Australia', name_es: 'Australia', region: 'Oceania', lat: -35.3, lon: 149.1, flag_emoji: '🇦🇺' },
  { iso3: 'BRA', name: 'Brazil', name_es: 'Brasil', region: 'South America', lat: -15.8, lon: -47.9, flag_emoji: '🇧🇷' },
  { iso3: 'IND', name: 'India', name_es: 'India', region: 'South Asia', lat: 28.6, lon: 77.2, flag_emoji: '🇮🇳' },
  { iso3: 'KOR', name: 'South Korea', name_es: 'Corea del Sur', region: 'East Asia', lat: 37.6, lon: 127.0, flag_emoji: '🇰🇷' },
  { iso3: 'NLD', name: 'Netherlands', name_es: 'Países Bajos', region: 'Europe', lat: 52.4, lon: 4.9, flag_emoji: '🇳🇱' },
  { iso3: 'ESP', name: 'Spain', name_es: 'España', region: 'Europe', lat: 40.4, lon: -3.7, flag_emoji: '🇪🇸' },
  { iso3: 'CHE', name: 'Switzerland', name_es: 'Suiza', region: 'Europe', lat: 46.9, lon: 7.4, flag_emoji: '🇨🇭' },
  { iso3: 'SGP', name: 'Singapore', name_es: 'Singapur', region: 'Southeast Asia', lat: 1.3, lon: 103.8, flag_emoji: '🇸🇬' },
  { iso3: 'RUS', name: 'Russia', name_es: 'Rusia', region: 'Europe', lat: 55.8, lon: 37.6, flag_emoji: '🇷🇺' },
  { iso3: 'MEX', name: 'Mexico', name_es: 'México', region: 'Latin America', lat: 19.4, lon: -99.1, flag_emoji: '🇲🇽' },
  { iso3: 'SAU', name: 'Saudi Arabia', name_es: 'Arabia Saudita', region: 'Middle East', lat: 24.7, lon: 46.7, flag_emoji: '🇸🇦' },
  { iso3: 'ZAF', name: 'South Africa', name_es: 'Sudáfrica', region: 'Africa', lat: -25.7, lon: 28.2, flag_emoji: '🇿🇦' },
  { iso3: 'NGA', name: 'Nigeria', name_es: 'Nigeria', region: 'Africa', lat: 9.1, lon: 7.5, flag_emoji: '🇳🇬' },
  { iso3: 'ARG', name: 'Argentina', name_es: 'Argentina', region: 'South America', lat: -34.6, lon: -58.4, flag_emoji: '🇦🇷' },
  { iso3: 'CHL', name: 'Chile', name_es: 'Chile', region: 'South America', lat: -33.5, lon: -70.6, flag_emoji: '🇨🇱' },
  { iso3: 'COL', name: 'Colombia', name_es: 'Colombia', region: 'South America', lat: 4.7, lon: -74.1, flag_emoji: '🇨🇴' },
  { iso3: 'IDN', name: 'Indonesia', name_es: 'Indonesia', region: 'Southeast Asia', lat: -6.2, lon: 106.8, flag_emoji: '🇮🇩' },
  { iso3: 'TUR', name: 'Turkey', name_es: 'Turquía', region: 'Europe', lat: 39.9, lon: 32.9, flag_emoji: '🇹🇷' },
  { iso3: 'POL', name: 'Poland', name_es: 'Polonia', region: 'Europe', lat: 52.2, lon: 21.0, flag_emoji: '🇵🇱' },
  { iso3: 'SWE', name: 'Sweden', name_es: 'Suecia', region: 'Europe', lat: 59.3, lon: 18.1, flag_emoji: '🇸🇪' },
  { iso3: 'ARE', name: 'UAE', name_es: 'Emiratos Árabes', region: 'Middle East', lat: 24.5, lon: 54.4, flag_emoji: '🇦🇪' },
  { iso3: 'EGY', name: 'Egypt', name_es: 'Egipto', region: 'Africa', lat: 30.1, lon: 31.2, flag_emoji: '🇪🇬' },
  { iso3: 'VNM', name: 'Vietnam', name_es: 'Vietnam', region: 'Southeast Asia', lat: 21.0, lon: 105.8, flag_emoji: '🇻🇳' },
]

// Major FDI corridors with realistic magnitudes (millions USD)
const CORRIDORS: Array<[string, string, number]> = [
  ['USA', 'GBR', 8000], ['USA', 'CAN', 12000], ['USA', 'DEU', 5000],
  ['USA', 'JPN', 4000], ['USA', 'NLD', 6000], ['USA', 'CHN', 3000],
  ['USA', 'AUS', 2500], ['USA', 'FRA', 3500], ['USA', 'CHE', 4500],
  ['USA', 'SGP', 2000], ['USA', 'BRA', 2000], ['USA', 'MEX', 3000],
  ['CHN', 'USA', 1500], ['CHN', 'BRA', 1800], ['CHN', 'ARG', 800],
  ['CHN', 'ZAF', 600], ['CHN', 'NGA', 500], ['CHN', 'AUS', 1200],
  ['CHN', 'EGY', 700], ['CHN', 'VNM', 900], ['CHN', 'IDN', 1100],
  ['DEU', 'USA', 6000], ['DEU', 'GBR', 3000], ['DEU', 'FRA', 2500],
  ['DEU', 'POL', 1800], ['DEU', 'CHN', 2200], ['DEU', 'ESP', 1500],
  ['GBR', 'USA', 7000], ['GBR', 'DEU', 2800], ['GBR', 'NLD', 3200],
  ['GBR', 'IND', 1500], ['GBR', 'AUS', 2000], ['GBR', 'SGP', 1200],
  ['JPN', 'USA', 5000], ['JPN', 'CHN', 2000], ['JPN', 'AUS', 1500],
  ['JPN', 'IND', 1200], ['JPN', 'VNM', 1800], ['JPN', 'IDN', 1400],
  ['NLD', 'USA', 5500], ['NLD', 'DEU', 2000], ['NLD', 'GBR', 3000],
  ['SGP', 'IND', 2000], ['SGP', 'IDN', 1200], ['SGP', 'VNM', 800],
  ['SAU', 'USA', 1500], ['SAU', 'EGY', 600], ['SAU', 'ARE', 800],
  ['AUS', 'USA', 2200], ['AUS', 'GBR', 1800], ['BRA', 'ARG', 500],
]

function generateFlows(): Flow[] {
  const flows: Flow[] = []
  let id = 0
  for (const [src, tgt, baseValue] of CORRIDORS) {
    for (let year = 2000; year <= 2023; year++) {
      // Simulate growth + noise using deterministic values (no Math.random for consistency)
      const yearFactor = 1 + (year - 2000) * 0.04
      const noiseIndex = (id % 7) / 10 + 0.7  // deterministic "noise" between 0.7 and 1.3
      const value_usd = Math.max(10, Math.round(baseValue * yearFactor * noiseIndex))
      flows.push({
        flow_id: `f${id++}`,
        source_country: src,
        target_country: tgt,
        year,
        value_usd,
        flow_type: 'FDI',
      })
    }
  }
  return flows
}

export const MOCK_FLOWS: Flow[] = generateFlows()
