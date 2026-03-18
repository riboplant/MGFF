import { FlowTypeFilter } from './Filters/FlowTypeFilter'
import { YearSlider } from './Filters/YearSlider'

export function Navbar() {
  return (
    <header
      className="fixed top-0 left-0 right-0 z-10 flex items-center gap-4 px-4 py-3"
      style={{ background: 'rgba(10,10,15,0.85)', backdropFilter: 'blur(8px)', borderBottom: '1px solid #1e1e2e' }}
    >
      <span className="text-sm font-bold tracking-widest text-white shrink-0">
        FINANCIAL FLOWS
      </span>
      <FlowTypeFilter />
      <div className="ml-auto shrink-0">
        <YearSlider />
      </div>
    </header>
  )
}
