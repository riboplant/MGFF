import { motion, AnimatePresence } from 'framer-motion'
import { useGlobeStore } from '../../store/globeStore'
import { useFiltersStore } from '../../store/filtersStore'
import { useCountry } from '../../hooks/useCountry'
import type { Country } from '../../types'
import { CountryBarChart } from '../Charts/CountryBarChart'
import { getFlowColor } from '../../utils/colorScale'
import { formatUSD } from '../../utils/formatters'

interface Props {
  countries: Country[]
}

export function CountryPanel({ countries }: Props) {
  const { selectedCountry, setSelectedCountry } = useGlobeStore()
  const { flowType } = useFiltersStore()
  const { data: countryDetail, isLoading, isError } = useCountry()

  const country = countries.find((c) => c.iso3 === selectedCountry)

  const topPartners = countryDetail?.summary.top_partners.map((iso3) => {
    const approxValue =
      (countryDetail.summary.total_inbound_usd + countryDetail.summary.total_outbound_usd) /
      countryDetail.summary.top_partners.length
    return { partner: iso3, value_usd: approxValue }
  }) ?? []

  return (
    <AnimatePresence>
      {selectedCountry && country && (
        <motion.div
          key={selectedCountry}
          initial={{ x: '100%', opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: '100%', opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 200 }}
          className="fixed top-14 right-0 bottom-0 w-80 overflow-y-auto p-4 flex flex-col gap-4"
          style={{
            background: 'rgba(18,18,26,0.9)',
            backdropFilter: 'blur(12px)',
            borderLeft: '1px solid #1e1e2e',
          }}
        >
          {/* Header */}
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xl">{country.flag_emoji}</p>
              <h2 className="text-base font-bold text-white">{country.name_es}</h2>
              <p className="text-xs text-slate-500">{country.region}</p>
            </div>
            <button
              onClick={() => setSelectedCountry(null)}
              className="text-slate-500 hover:text-white text-lg leading-none"
            >
              ✕
            </button>
          </div>

          {isLoading && (
            <p className="text-sm text-slate-400 animate-pulse">Cargando datos...</p>
          )}

          {isError && (
            <p className="text-sm text-red-400">Error al cargar datos.</p>
          )}

          {countryDetail && (
            <>
              {/* Summary totals */}
              <div className="grid grid-cols-2 gap-2">
                <div className="p-2 rounded" style={{ background: '#1e1e2e' }}>
                  <p className="text-xs text-slate-400">Entradas</p>
                  <p className="text-sm font-mono font-bold text-white">
                    {formatUSD(countryDetail.summary.total_inbound_usd)}
                  </p>
                </div>
                <div className="p-2 rounded" style={{ background: '#1e1e2e' }}>
                  <p className="text-xs text-slate-400">Salidas</p>
                  <p className="text-sm font-mono font-bold text-white">
                    {formatUSD(countryDetail.summary.total_outbound_usd)}
                  </p>
                </div>
              </div>

              {/* Top partners */}
              <div>
                <h3 className="text-xs font-semibold text-slate-400 uppercase mb-2">
                  Top socios
                </h3>
                {topPartners.length > 0 ? (
                  <CountryBarChart data={topPartners} color={getFlowColor(flowType)} />
                ) : (
                  <p className="text-sm text-slate-500">Sin datos disponibles</p>
                )}
              </div>
            </>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  )
}
