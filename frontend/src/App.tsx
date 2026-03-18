import { GlobeView } from './components/Globe/GlobeView'
import { Navbar } from './components/Navbar'

export default function App() {
  return (
    <div className="w-screen h-screen overflow-hidden" style={{ background: '#0a0a0f' }}>
      <Navbar />
      <div className="pt-14 w-full h-full">
        <GlobeView />
      </div>
    </div>
  )
}
