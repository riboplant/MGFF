import type { FlowType } from '../../types'
import { useFiltersStore } from '../../store/filtersStore'
import { getFlowColor } from '../../utils/colorScale'
import { FLOW_LABEL } from '../../utils/theme'

const FLOW_TYPES: FlowType[] = [
  'FDI', 'REMITTANCES', 'TRADE_EXPORT', 'TRADE_IMPORT', 'DEBT',
]

export function FlowTypeFilter() {
  const { flowType, setFlowType } = useFiltersStore()

  return (
    <div className="flex gap-2 overflow-x-auto">
      {FLOW_TYPES.map((type) => {
        const color = getFlowColor(type)
        const active = flowType === type
        return (
          <button
            key={type}
            onClick={() => setFlowType(type)}
            className="px-3 py-1 rounded-full text-xs font-medium transition-all whitespace-nowrap"
            style={{
              background: active ? color : 'transparent',
              border: `1px solid ${color}`,
              color: active ? '#0a0a0f' : color,
            }}
          >
            {FLOW_LABEL[type]}
          </button>
        )
      })}
    </div>
  )
}
