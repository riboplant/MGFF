import { GlobeView } from './components/Globe/GlobeView'
import { Navbar } from './components/Navbar'
import { CountryPanel } from './components/Panels/CountryPanel'

export default function App() {
  return (
    <div className="w-screen h-screen overflow-hidden" style={{ background: '#0a0a0f' }}>
      <Navbar />
      <div className="pt-14 w-full h-full">
        <GlobeView />
      </div>
      <CountryPanel />
    </div>
  )
}
