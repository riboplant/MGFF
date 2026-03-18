import { useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useGlobeStore } from '../../store/globeStore'
import { useFiltersStore } from '../../store/filtersStore'
import { MOCK_FLOWS, MOCK_COUNTRIES } from '../../data/mockFlows'
import { CountryBarChart } from '../Charts/CountryBarChart'
import { FlowDetails } from './FlowDetails'
import { getFlowColor } from '../../utils/colorScale'

export function CountryPanel() {
  const { selectedCountry, setSelectedCountry } = useGlobeStore()
  const { flowType, year } = useFiltersStore()

  const country = MOCK_COUNTRIES.find((c) => c.iso3 === selectedCountry)

  const topPartners = useMemo(() => {
    if (!selectedCountry) return []
    const totals = new Map<string, number>()
    MOCK_FLOWS.filter(
      (f) =>
        f.flow_type === flowType &&
        (f.source_country === selectedCountry || f.target_country === selectedCountry),
    ).forEach((f) => {
      const partner =
        f.source_country === selectedCountry ? f.target_country : f.source_country
      totals.set(partner, (totals.get(partner) ?? 0) + f.value_usd)
    })
    return [...totals.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5)
      .map(([partner, value_usd]) => ({ partner, value_usd }))
  }, [selectedCountry, flowType])

  const countryFlows = useMemo(
    () =>
      MOCK_FLOWS.filter(
        (f) =>
          f.source_country === selectedCountry ||
          f.target_country === selectedCountry,
      ),
    [selectedCountry],
  )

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

          {/* Top partners */}
          <div>
            <h3 className="text-xs font-semibold text-slate-400 uppercase mb-2">
              Top socios — {year}
            </h3>
            {topPartners.length > 0 ? (
              <CountryBarChart data={topPartners} color={getFlowColor(flowType)} />
            ) : (
              <p className="text-sm text-slate-500">Sin datos disponibles</p>
            )}
          </div>

          {/* Flow details */}
          <div>
            <h3 className="text-xs font-semibold text-slate-400 uppercase mb-2">
              Por tipo — {year}
            </h3>
            <FlowDetails flows={countryFlows} year={year} />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
