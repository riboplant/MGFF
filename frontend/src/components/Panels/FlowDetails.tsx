import type { Flow, FlowType } from '../../types'
import { getFlowColor } from '../../utils/colorScale'
import { FLOW_LABEL } from '../../utils/theme'
import { formatUSD } from '../../utils/formatters'

interface Props {
  flows: Flow[]
  year: number
}

export function FlowDetails({ flows, year }: Props) {
  const byType = flows.reduce<Record<FlowType, number>>(
    (acc, f) => {
      if (f.year === year) acc[f.flow_type] = (acc[f.flow_type] ?? 0) + f.value_usd
      return acc
    },
    {} as Record<FlowType, number>,
  )

  const entries = Object.entries(byType) as [FlowType, number][]
  if (entries.length === 0) {
    return <p className="text-sm text-slate-500">Sin datos disponibles</p>
  }

  return (
    <div className="flex flex-col gap-2">
      {entries.sort((a, b) => b[1] - a[1]).map(([type, value]) => (
        <div key={type} className="flex items-center justify-between">
          <span
            className="text-xs font-medium"
            style={{ color: getFlowColor(type) }}
          >
            {FLOW_LABEL[type]}
          </span>
          <span className="text-xs font-mono text-slate-300">{formatUSD(value)}</span>
        </div>
      ))}
    </div>
  )
}
