export type FlowType =
  | 'FDI'
  | 'REMITTANCES'
  | 'TRADE_EXPORT'
  | 'TRADE_IMPORT'
  | 'DEBT'

export interface Flow {
  flow_id: string
  source_country: string // ISO3
  target_country: string // ISO3
  year: number
  value_usd: number // millions
  flow_type: FlowType
}

export interface Country {
  iso3: string
  iso2: string
  name: string
  name_es: string
  region: string
  lat: number
  lon: number
  flag_emoji: string
}

export interface CountrySummary {
  top_partners: Array<{
    iso3: string
    total_value: number
  }>
  top_flow_type: FlowType
  total_inbound_usd: number
  total_outbound_usd: number
}

export interface CountryDetail extends Country {
  summary: CountrySummary
}

export interface FlowsResponse {
  flows: Flow[]
  total: number
  metadata: {
    year_range: [number, number]
  }
}

export type FilterState = {
  flowType: FlowType
  year: number
}
