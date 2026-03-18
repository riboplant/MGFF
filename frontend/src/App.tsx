import { GlobeView } from './components/Globe/GlobeView'
import { Navbar } from './components/Navbar'
import { CountryPanel } from './components/Panels/CountryPanel'
import { useCountries } from './hooks/useCountries'

export default function App() {
  const { data: countries = [] } = useCountries()

  return (
    <div className="w-screen h-screen overflow-hidden" style={{ background: '#0a0a0f' }}>
      <Navbar />
      <div className="pt-14 w-full h-full">
        <GlobeView countries={countries} />
      </div>
      <CountryPanel countries={countries} />
    </div>
  )
}
