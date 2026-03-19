import { useFiltersStore } from '../../store/filtersStore'

const MIN_YEAR = 1990
const MAX_YEAR = 2024

export function YearSlider() {
  const { year, setYear } = useFiltersStore()

  return (
    <div className="flex items-center gap-2">
      <span className="text-xs text-slate-400">{MIN_YEAR}</span>
      <input
        type="range"
        min={MIN_YEAR}
        max={MAX_YEAR}
        value={year}
        onChange={(e) => setYear(Number(e.target.value))}
        className="w-32 accent-blue-400"
      />
      <span
        className="text-xs font-mono font-bold text-white min-w-[2.5rem]"
        style={{ fontFamily: 'JetBrains Mono, monospace' }}
      >
        {year}
      </span>
    </div>
  )
}
