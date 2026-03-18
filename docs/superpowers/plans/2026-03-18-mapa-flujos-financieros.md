# Mapa Global de Flujos Financieros — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a 3D globe web app that visualizes global financial flows between countries, with filters, a country side panel, and a FastAPI + DuckDB backend serving synthetic data.

**Architecture:** Globe-first in three phases — Phase 1 wires up the globe with in-memory mock data (no backend), Phase 2 adds controls and the country panel, Phase 3 replaces mocks with a FastAPI+DuckDB backend. All state flows through Zustand; data fetching via React Query (Phase 3).

**Tech Stack:** React 18, Vite, TypeScript strict, globe.gl, D3.js, Tailwind CSS v4, Framer Motion, Zustand, React Query, FastAPI, DuckDB, cachetools, Vitest, pytest

---

## File Map

### Root
- Create: `package.json` — npm workspace root, dev/generate scripts
- Create: `.gitignore` — ignore node_modules, venv, __pycache__, data/processed

### data-pipeline/
- Create: `data-pipeline/generate_synthetic.py` — generates `flows.parquet` + `countries.parquet` → `backend/data/processed/`

### backend/
- Create: `backend/main.py` — FastAPI app with CORS
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `backend/routers/flows.py` — GET /api/flows
- Create: `backend/routers/countries.py` — GET /api/countries/{iso3}
- Create: `backend/services/db.py` — singleton DuckDB connection + helpers
- Create: `backend/services/cache.py` — TTLCache wrapper
- Create: `backend/tests/test_smoke.py` — smoke tests

### frontend/
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json` — strict mode
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/types/index.ts` — all shared TypeScript types
- Create: `frontend/src/types/globe.d.ts` — globe.gl type shim
- Create: `frontend/src/utils/theme.ts` — color constants
- Create: `frontend/src/utils/colorScale.ts` — flow type → color
- Create: `frontend/src/utils/formatters.ts` — number/currency formatting
- Create: `frontend/src/utils/geoUtils.ts` — coordinate helpers
- Create: `frontend/src/store/globeStore.ts` — selected country + camera
- Create: `frontend/src/store/filtersStore.ts` — active flow type + year
- Create: `frontend/src/data/mockFlows.ts` — in-memory synthetic data (deleted in Phase 3)
- Create: `frontend/src/components/Globe/arcConfig.ts` — arc config helpers
- Create: `frontend/src/components/Globe/pointConfig.ts` — point config helpers
- Create: `frontend/src/components/Globe/GlobeView.tsx` — single `<Globe>` element
- Create: `frontend/src/components/Navbar.tsx`
- Create: `frontend/src/components/Filters/FlowTypeFilter.tsx`
- Create: `frontend/src/components/Filters/YearSlider.tsx`
- Create: `frontend/src/components/Panels/CountryPanel.tsx`
- Create: `frontend/src/components/Panels/FlowDetails.tsx`
- Create: `frontend/src/components/Charts/CountryBarChart.tsx`
- Create: `frontend/src/hooks/useFlows.ts` — React Query for /api/flows (Phase 3)
- Create: `frontend/src/hooks/useCountry.ts` — React Query for /api/countries (Phase 3)
- Create: `frontend/src/tests/colorScale.test.ts`
- Create: `frontend/src/tests/formatters.test.ts`
- Create: `frontend/src/tests/geoUtils.test.ts`

---

## Phase 0: Monorepo Scaffold

### Task 1: Root workspace + gitignore

**Files:**
- Create: `package.json`
- Modify: `.gitignore`

- [ ] **Step 1: Create root package.json**

```json
{
  "name": "mgff",
  "private": true,
  "workspaces": ["frontend"],
  "scripts": {
    "dev": "concurrently \"npm run dev --workspace=frontend\" \"cd backend && uvicorn main:app --reload --port 8000\"",
    "generate": "python data-pipeline/generate_synthetic.py",
    "test": "npm run test --workspace=frontend && cd backend && python -m pytest"
  },
  "devDependencies": {
    "concurrently": "^9.0.0"
  }
}
```

- [ ] **Step 2: Update .gitignore**

Add to `.gitignore`:
```
node_modules/
frontend/dist/
backend/venv/
backend/__pycache__/
backend/**/__pycache__/
backend/data/processed/
*.parquet
.env
```

- [ ] **Step 3: Install root devDependencies**

```bash
cd /path/to/MGFF
npm install
```

- [ ] **Step 4: Commit**

```bash
git add package.json .gitignore package-lock.json
git commit -m "chore: init monorepo workspace root"
```

---

### Task 2: Frontend scaffold (Vite + React + TypeScript + Tailwind v4)

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`

- [ ] **Step 1: Scaffold Vite project**

```bash
cd /path/to/MGFF
npm create vite@latest frontend -- --template react-ts
```

- [ ] **Step 2: Install dependencies**

```bash
cd frontend
npm install globe.gl three @types/three d3 @types/d3 zustand @tanstack/react-query framer-motion
npm install -D vitest @vitest/ui jsdom @testing-library/react @testing-library/jest-dom
npm install tailwindcss @tailwindcss/vite
```

- [ ] **Step 3: Configure Tailwind v4 in vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
})
```

- [ ] **Step 4: Add Tailwind import to src/index.css**

Replace contents of `frontend/src/index.css` with:
```css
@import "tailwindcss";
```

- [ ] **Step 5: Configure TypeScript strict mode**

Replace `frontend/tsconfig.json` with:
```json
{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 6: Add Vitest config to vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/tests/setup.ts'],
  },
})
```

Create `frontend/src/tests/setup.ts`:
```typescript
import '@testing-library/jest-dom'
```

- [ ] **Step 7: Add test script to frontend/package.json**

In the `"scripts"` section, ensure:
```json
"test": "vitest run",
"test:watch": "vitest"
```

- [ ] **Step 8: Verify TypeScript compiles**

```bash
cd frontend
npx tsc --noEmit
```
Expected: no errors

- [ ] **Step 9: Commit**

```bash
git add frontend/
git commit -m "chore: scaffold frontend (Vite + React + TypeScript + Tailwind v4)"
```

---

## Phase 1: Globe with In-Memory Data

### Task 3: TypeScript types

**Files:**
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/types/globe.d.ts`

- [ ] **Step 1: Create shared types**

`frontend/src/types/index.ts`:
```typescript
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
  name: string
  name_es: string
  region: string
  lat: number
  lon: number
  flag_emoji: string
}

export interface CountrySummary {
  top_partners: string[]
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
```

- [ ] **Step 2: Create globe.gl type shim**

`frontend/src/types/globe.d.ts`:
```typescript
declare module 'globe.gl' {
  interface GlobeProps {
    backgroundColor?: string
    globeImageUrl?: string
    atmosphereColor?: string
    atmosphereAltitude?: number
    arcsData?: unknown[]
    arcStartLat?: (d: unknown) => number
    arcStartLng?: (d: unknown) => number
    arcEndLat?: (d: unknown) => number
    arcEndLng?: (d: unknown) => number
    arcColor?: (d: unknown) => string
    arcAltitude?: number
    arcStroke?: (d: unknown) => number
    arcDashLength?: number
    arcDashGap?: number
    arcDashAnimateTime?: number
    pointsData?: unknown[]
    pointLat?: (d: unknown) => number
    pointLng?: (d: unknown) => number
    pointColor?: (d: unknown) => string
    pointAltitude?: number
    pointRadius?: number
    onPointClick?: (d: unknown) => void
    width?: number
    height?: number
  }

  const Globe: React.FC<GlobeProps>
  export default Globe
}
```

- [ ] **Step 3: Verify types compile**

```bash
cd frontend && npx tsc --noEmit
```
Expected: no errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/types/
git commit -m "feat: add shared TypeScript types and globe.gl shim"
```

---

### Task 4: Theme + colorScale (with tests)

**Files:**
- Create: `frontend/src/utils/theme.ts`
- Create: `frontend/src/utils/colorScale.ts`
- Create: `frontend/src/tests/colorScale.test.ts`

- [ ] **Step 1: Write the failing test**

`frontend/src/tests/colorScale.test.ts`:
```typescript
import { describe, it, expect } from 'vitest'
import { getFlowColor, FLOW_COLORS } from '../utils/colorScale'

describe('getFlowColor', () => {
  it('returns the correct color for FDI', () => {
    expect(getFlowColor('FDI')).toBe('#3a86ff')
  })

  it('returns the correct color for REMITTANCES', () => {
    expect(getFlowColor('REMITTANCES')).toBe('#8338ec')
  })

  it('returns the correct color for TRADE_EXPORT', () => {
    expect(getFlowColor('TRADE_EXPORT')).toBe('#06d6a0')
  })

  it('returns the correct color for TRADE_IMPORT', () => {
    expect(getFlowColor('TRADE_IMPORT')).toBe('#ffbe0b')
  })

  it('returns the correct color for DEBT', () => {
    expect(getFlowColor('DEBT')).toBe('#ff006e')
  })

  it('FLOW_COLORS has all 5 flow types', () => {
    expect(Object.keys(FLOW_COLORS)).toHaveLength(5)
  })
})
```

- [ ] **Step 2: Run to verify it fails**

```bash
cd frontend && npx vitest run src/tests/colorScale.test.ts
```
Expected: FAIL — module not found

- [ ] **Step 3: Create theme.ts**

`frontend/src/utils/theme.ts`:
```typescript
export const COLORS = {
  bg: '#0a0a0f',
  surface: '#12121a',
  border: '#1e1e2e',
  textPrimary: '#e2e8f0',
  textSecondary: '#64748b',
  accent: '#3a86ff',
} as const

export const FLOW_LABEL: Record<string, string> = {
  FDI: 'Inversión Extranjera',
  REMITTANCES: 'Remesas',
  TRADE_EXPORT: 'Exportaciones',
  TRADE_IMPORT: 'Importaciones',
  DEBT: 'Deuda Soberana',
}
```

- [ ] **Step 4: Create colorScale.ts**

`frontend/src/utils/colorScale.ts`:
```typescript
import type { FlowType } from '../types'

export const FLOW_COLORS: Record<FlowType, string> = {
  FDI: '#3a86ff',
  REMITTANCES: '#8338ec',
  TRADE_EXPORT: '#06d6a0',
  TRADE_IMPORT: '#ffbe0b',
  DEBT: '#ff006e',
}

export function getFlowColor(flowType: FlowType): string {
  return FLOW_COLORS[flowType]
}
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd frontend && npx vitest run src/tests/colorScale.test.ts
```
Expected: PASS (6 tests)

- [ ] **Step 6: Commit**

```bash
git add frontend/src/utils/theme.ts frontend/src/utils/colorScale.ts frontend/src/tests/colorScale.test.ts
git commit -m "feat: add theme constants and colorScale utility"
```

---

### Task 5: formatters.ts (with tests)

**Files:**
- Create: `frontend/src/utils/formatters.ts`
- Create: `frontend/src/tests/formatters.test.ts`

- [ ] **Step 1: Write the failing test**

`frontend/src/tests/formatters.test.ts`:
```typescript
import { describe, it, expect } from 'vitest'
import { formatUSD, formatMillions, formatYear } from '../utils/formatters'

describe('formatUSD', () => {
  it('formats millions correctly', () => {
    expect(formatUSD(1250.5)).toBe('USD 1.251M')
  })

  it('formats billions (>=1000M) with B suffix', () => {
    expect(formatUSD(48000)).toBe('USD 48.0B')
  })

  it('formats small values without suffix', () => {
    expect(formatUSD(10)).toBe('USD 10M')
  })
})

describe('formatMillions', () => {
  it('returns integer string for whole numbers', () => {
    expect(formatMillions(100)).toBe('100')
  })

  it('returns one decimal for non-whole', () => {
    expect(formatMillions(100.5)).toBe('100.5')
  })
})

describe('formatYear', () => {
  it('returns year as string', () => {
    expect(formatYear(2022)).toBe('2022')
  })
})
```

- [ ] **Step 2: Run to verify it fails**

```bash
cd frontend && npx vitest run src/tests/formatters.test.ts
```
Expected: FAIL — module not found

- [ ] **Step 3: Implement formatters.ts**

`frontend/src/utils/formatters.ts`:
```typescript
export function formatUSD(millions: number): string {
  if (millions >= 1000) {
    return `USD ${(millions / 1000).toFixed(1)}B`
  }
  if (Number.isInteger(millions)) {
    return `USD ${millions}M`
  }
  return `USD ${millions.toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g, '.')}M`
}

export function formatMillions(value: number): string {
  if (Number.isInteger(value)) return String(value)
  return value.toFixed(1)
}

export function formatYear(year: number): string {
  return String(year)
}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd frontend && npx vitest run src/tests/formatters.test.ts
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/utils/formatters.ts frontend/src/tests/formatters.test.ts
git commit -m "feat: add formatters utility"
```

---

### Task 6: geoUtils.ts (with tests)

**Files:**
- Create: `frontend/src/utils/geoUtils.ts`
- Create: `frontend/src/tests/geoUtils.test.ts`

- [ ] **Step 1: Write the failing test**

`frontend/src/tests/geoUtils.test.ts`:
```typescript
import { describe, it, expect } from 'vitest'
import { arcAltitudeForValue, clampArcs } from '../utils/geoUtils'
import type { Flow } from '../types'

const makeFlow = (value_usd: number, i: number): Flow => ({
  flow_id: `f${i}`,
  source_country: 'USA',
  target_country: 'ARG',
  year: 2022,
  value_usd,
  flow_type: 'FDI',
})

describe('arcAltitudeForValue', () => {
  it('returns a positive number for value >= 10', () => {
    expect(arcAltitudeForValue(100)).toBeGreaterThan(0)
  })

  it('is safe for minimum value (10)', () => {
    expect(arcAltitudeForValue(10)).toBeGreaterThan(0)
  })

  it('larger values produce larger strokes', () => {
    expect(arcAltitudeForValue(10000)).toBeGreaterThan(arcAltitudeForValue(100))
  })
})

describe('clampArcs', () => {
  it('returns all flows when <= 500', () => {
    const flows = Array.from({ length: 10 }, (_, i) => makeFlow(100, i))
    expect(clampArcs(flows).length).toBe(10)
  })

  it('returns top 500 by value_usd when > 500', () => {
    const flows = Array.from({ length: 600 }, (_, i) => makeFlow(600 - i, i))
    const result = clampArcs(flows)
    expect(result.length).toBe(500)
    expect(result[0].value_usd).toBe(600)
    expect(result[499].value_usd).toBe(101)
  })
})
```

- [ ] **Step 2: Run to verify it fails**

```bash
cd frontend && npx vitest run src/tests/geoUtils.test.ts
```
Expected: FAIL

- [ ] **Step 3: Implement geoUtils.ts**

`frontend/src/utils/geoUtils.ts`:
```typescript
import type { Flow } from '../types'

export function arcAltitudeForValue(value_usd: number): number {
  return Math.log(Math.max(value_usd, 10)) / 10
}

export function clampArcs(flows: Flow[], max = 500): Flow[] {
  if (flows.length <= max) return flows
  return [...flows].sort((a, b) => b.value_usd - a.value_usd).slice(0, max)
}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd frontend && npx vitest run src/tests/geoUtils.test.ts
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/utils/geoUtils.ts frontend/src/tests/geoUtils.test.ts
git commit -m "feat: add geoUtils (arcAltitude, clampArcs)"
```

---

### Task 7: Zustand stores

**Files:**
- Create: `frontend/src/store/globeStore.ts`
- Create: `frontend/src/store/filtersStore.ts`

- [ ] **Step 1: Create globeStore**

`frontend/src/store/globeStore.ts`:
```typescript
import { create } from 'zustand'

interface GlobeState {
  selectedCountry: string | null // ISO3
  setSelectedCountry: (iso3: string | null) => void
}

export const useGlobeStore = create<GlobeState>((set) => ({
  selectedCountry: null,
  setSelectedCountry: (iso3) => set({ selectedCountry: iso3 }),
}))
```

- [ ] **Step 2: Create filtersStore**

`frontend/src/store/filtersStore.ts`:
```typescript
import { create } from 'zustand'
import type { FlowType } from '../types'

interface FiltersState {
  flowType: FlowType
  year: number
  setFlowType: (flowType: FlowType) => void
  setYear: (year: number) => void
}

export const useFiltersStore = create<FiltersState>((set) => ({
  flowType: 'FDI',
  year: 2022,
  setFlowType: (flowType) => set({ flowType }),
  setYear: (year) => set({ year }),
}))
```

- [ ] **Step 3: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```
Expected: no errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/store/
git commit -m "feat: add Zustand stores (globe, filters)"
```

---

### Task 8: Mock flows data (in-memory synthetic data)

**Files:**
- Create: `frontend/src/data/mockFlows.ts`

- [ ] **Step 1: Create mockFlows.ts**

This file provides ~300 FDI flows between 30 countries (2000–2023) and a countries list. Values are simplified but plausible.

`frontend/src/data/mockFlows.ts`:
```typescript
import type { Flow, Country } from '../types'

export const MOCK_COUNTRIES: Country[] = [
  { iso3: 'USA', name: 'United States', name_es: 'Estados Unidos', region: 'North America', lat: 38.9, lon: -77.0, flag_emoji: '🇺🇸' },
  { iso3: 'CHN', name: 'China', name_es: 'China', region: 'East Asia', lat: 39.9, lon: 116.4, flag_emoji: '🇨🇳' },
  { iso3: 'DEU', name: 'Germany', name_es: 'Alemania', region: 'Europe', lat: 52.5, lon: 13.4, flag_emoji: '🇩🇪' },
  { iso3: 'GBR', name: 'United Kingdom', name_es: 'Reino Unido', region: 'Europe', lat: 51.5, lon: -0.1, flag_emoji: '🇬🇧' },
  { iso3: 'JPN', name: 'Japan', name_es: 'Japón', region: 'East Asia', lat: 35.7, lon: 139.7, flag_emoji: '🇯🇵' },
  { iso3: 'FRA', name: 'France', name_es: 'Francia', region: 'Europe', lat: 48.9, lon: 2.3, flag_emoji: '🇫🇷' },
  { iso3: 'CAN', name: 'Canada', name_es: 'Canadá', region: 'North America', lat: 45.4, lon: -75.7, flag_emoji: '🇨🇦' },
  { iso3: 'AUS', name: 'Australia', name_es: 'Australia', region: 'Oceania', lat: -35.3, lon: 149.1, flag_emoji: '🇦🇺' },
  { iso3: 'BRA', name: 'Brazil', name_es: 'Brasil', region: 'South America', lat: -15.8, lon: -47.9, flag_emoji: '🇧🇷' },
  { iso3: 'IND', name: 'India', name_es: 'India', region: 'South Asia', lat: 28.6, lon: 77.2, flag_emoji: '🇮🇳' },
  { iso3: 'KOR', name: 'South Korea', name_es: 'Corea del Sur', region: 'East Asia', lat: 37.6, lon: 127.0, flag_emoji: '🇰🇷' },
  { iso3: 'NLD', name: 'Netherlands', name_es: 'Países Bajos', region: 'Europe', lat: 52.4, lon: 4.9, flag_emoji: '🇳🇱' },
  { iso3: 'ESP', name: 'Spain', name_es: 'España', region: 'Europe', lat: 40.4, lon: -3.7, flag_emoji: '🇪🇸' },
  { iso3: 'CHE', name: 'Switzerland', name_es: 'Suiza', region: 'Europe', lat: 46.9, lon: 7.4, flag_emoji: '🇨🇭' },
  { iso3: 'SGP', name: 'Singapore', name_es: 'Singapur', region: 'Southeast Asia', lat: 1.3, lon: 103.8, flag_emoji: '🇸🇬' },
  { iso3: 'RUS', name: 'Russia', name_es: 'Rusia', region: 'Europe', lat: 55.8, lon: 37.6, flag_emoji: '🇷🇺' },
  { iso3: 'MEX', name: 'Mexico', name_es: 'México', region: 'Latin America', lat: 19.4, lon: -99.1, flag_emoji: '🇲🇽' },
  { iso3: 'SAU', name: 'Saudi Arabia', name_es: 'Arabia Saudita', region: 'Middle East', lat: 24.7, lon: 46.7, flag_emoji: '🇸🇦' },
  { iso3: 'ZAF', name: 'South Africa', name_es: 'Sudáfrica', region: 'Africa', lat: -25.7, lon: 28.2, flag_emoji: '🇿🇦' },
  { iso3: 'NGA', name: 'Nigeria', name_es: 'Nigeria', region: 'Africa', lat: 9.1, lon: 7.5, flag_emoji: '🇳🇬' },
  { iso3: 'ARG', name: 'Argentina', name_es: 'Argentina', region: 'South America', lat: -34.6, lon: -58.4, flag_emoji: '🇦🇷' },
  { iso3: 'CHL', name: 'Chile', name_es: 'Chile', region: 'South America', lat: -33.5, lon: -70.6, flag_emoji: '🇨🇱' },
  { iso3: 'COL', name: 'Colombia', name_es: 'Colombia', region: 'South America', lat: 4.7, lon: -74.1, flag_emoji: '🇨🇴' },
  { iso3: 'IDN', name: 'Indonesia', name_es: 'Indonesia', region: 'Southeast Asia', lat: -6.2, lon: 106.8, flag_emoji: '🇮🇩' },
  { iso3: 'TUR', name: 'Turkey', name_es: 'Turquía', region: 'Europe', lat: 39.9, lon: 32.9, flag_emoji: '🇹🇷' },
  { iso3: 'POL', name: 'Poland', name_es: 'Polonia', region: 'Europe', lat: 52.2, lon: 21.0, flag_emoji: '🇵🇱' },
  { iso3: 'SWE', name: 'Sweden', name_es: 'Suecia', region: 'Europe', lat: 59.3, lon: 18.1, flag_emoji: '🇸🇪' },
  { iso3: 'ARE', name: 'UAE', name_es: 'Emiratos Árabes', region: 'Middle East', lat: 24.5, lon: 54.4, flag_emoji: '🇦🇪' },
  { iso3: 'EGY', name: 'Egypt', name_es: 'Egipto', region: 'Africa', lat: 30.1, lon: 31.2, flag_emoji: '🇪🇬' },
  { iso3: 'VNM', name: 'Vietnam', name_es: 'Vietnam', region: 'Southeast Asia', lat: 21.0, lon: 105.8, flag_emoji: '🇻🇳' },
]

// Major FDI corridors with realistic magnitudes (millions USD)
const CORRIDORS: Array<[string, string, number]> = [
  ['USA', 'GBR', 8000], ['USA', 'CAN', 12000], ['USA', 'DEU', 5000],
  ['USA', 'JPN', 4000], ['USA', 'NLD', 6000], ['USA', 'CHN', 3000],
  ['USA', 'AUS', 2500], ['USA', 'FRA', 3500], ['USA', 'CHE', 4500],
  ['USA', 'SGP', 2000], ['USA', 'BRA', 2000], ['USA', 'MEX', 3000],
  ['CHN', 'USA', 1500], ['CHN', 'BRA', 1800], ['CHN', 'ARG', 800],
  ['CHN', 'ZAF', 600], ['CHN', 'NGA', 500], ['CHN', 'AUS', 1200],
  ['CHN', 'EGY', 700], ['CHN', 'VNM', 900], ['CHN', 'IDN', 1100],
  ['DEU', 'USA', 6000], ['DEU', 'GBR', 3000], ['DEU', 'FRA', 2500],
  ['DEU', 'POL', 1800], ['DEU', 'CHN', 2200], ['DEU', 'ESP', 1500],
  ['GBR', 'USA', 7000], ['GBR', 'DEU', 2800], ['GBR', 'NLD', 3200],
  ['GBR', 'IND', 1500], ['GBR', 'AUS', 2000], ['GBR', 'SGP', 1200],
  ['JPN', 'USA', 5000], ['JPN', 'CHN', 2000], ['JPN', 'AUS', 1500],
  ['JPN', 'IND', 1200], ['JPN', 'VNM', 1800], ['JPN', 'IDN', 1400],
  ['NLD', 'USA', 5500], ['NLD', 'DEU', 2000], ['NLD', 'GBR', 3000],
  ['SGP', 'IND', 2000], ['SGP', 'IDN', 1200], ['SGP', 'VNM', 800],
  ['SAU', 'USA', 1500], ['SAU', 'EGY', 600], ['SAU', 'ARE', 800],
  ['AUS', 'USA', 2200], ['AUS', 'GBR', 1800], ['BRA', 'ARG', 500],
]

function generateFlows(): Flow[] {
  const flows: Flow[] = []
  let id = 0
  for (const [src, tgt, baseValue] of CORRIDORS) {
    for (let year = 2000; year <= 2023; year++) {
      // Simulate growth + noise
      const yearFactor = 1 + (year - 2000) * 0.04
      const noise = 0.7 + Math.random() * 0.6
      const value_usd = Math.max(10, Math.round(baseValue * yearFactor * noise))
      flows.push({
        flow_id: `f${id++}`,
        source_country: src,
        target_country: tgt,
        year,
        value_usd,
        flow_type: 'FDI',
      })
    }
  }
  return flows
}

export const MOCK_FLOWS: Flow[] = generateFlows()
```

- [ ] **Step 2: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```
Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add frontend/src/data/mockFlows.ts
git commit -m "feat: add mock flows data (50 corridors × 24 years)"
```

---

### Task 9: Globe configuration helpers

**Files:**
- Create: `frontend/src/components/Globe/arcConfig.ts`
- Create: `frontend/src/components/Globe/pointConfig.ts`

- [ ] **Step 1: Create arcConfig.ts**

`frontend/src/components/Globe/arcConfig.ts`:
```typescript
import type { Flow, Country } from '../../types'
import { getFlowColor } from '../../utils/colorScale'
import { arcAltitudeForValue } from '../../utils/geoUtils'

export interface ArcDatum {
  flow: Flow
  startLat: number
  startLng: number
  endLat: number
  endLng: number
}

export function buildArcData(
  flows: Flow[],
  countries: Country[],
): ArcDatum[] {
  const countryMap = new Map(countries.map((c) => [c.iso3, c]))
  const arcs: ArcDatum[] = []
  for (const flow of flows) {
    const src = countryMap.get(flow.source_country)
    const tgt = countryMap.get(flow.target_country)
    if (!src || !tgt) continue
    arcs.push({
      flow,
      startLat: src.lat,
      startLng: src.lon,
      endLat: tgt.lat,
      endLng: tgt.lon,
    })
  }
  return arcs
}

export const arcGlobeProps = {
  arcStartLat: (d: unknown) => (d as ArcDatum).startLat,
  arcStartLng: (d: unknown) => (d as ArcDatum).startLng,
  arcEndLat: (d: unknown) => (d as ArcDatum).endLat,
  arcEndLng: (d: unknown) => (d as ArcDatum).endLng,
  arcColor: (d: unknown) => getFlowColor((d as ArcDatum).flow.flow_type),
  arcAltitude: 0.3,
  arcStroke: (d: unknown) => arcAltitudeForValue((d as ArcDatum).flow.value_usd),
  arcDashLength: 0.4,
  arcDashGap: 0.2,
  arcDashAnimateTime: 2000,
}
```

- [ ] **Step 2: Create pointConfig.ts**

`frontend/src/components/Globe/pointConfig.ts`:
```typescript
import type { Country } from '../../types'

export const pointGlobeProps = {
  pointLat: (d: unknown) => (d as Country).lat,
  pointLng: (d: unknown) => (d as Country).lon,
  pointColor: (_d: unknown) => '#ffffff',
  pointAltitude: 0.01,
  pointRadius: 0.4,
}
```

- [ ] **Step 3: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```
Expected: no errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/Globe/
git commit -m "feat: add arc and point config helpers for globe.gl"
```

---

### Task 10: GlobeView component

**Files:**
- Create: `frontend/src/components/Globe/GlobeView.tsx`

- [ ] **Step 1: Create GlobeView.tsx**

`frontend/src/components/Globe/GlobeView.tsx`:
```typescript
import { useMemo, useRef, useEffect } from 'react'
import Globe from 'globe.gl'
import type { Country } from '../../types'
import { useFiltersStore } from '../../store/filtersStore'
import { useGlobeStore } from '../../store/globeStore'
import { MOCK_FLOWS, MOCK_COUNTRIES } from '../../data/mockFlows'
import { buildArcData, arcGlobeProps } from './arcConfig'
import { pointGlobeProps } from './pointConfig'
import { clampArcs } from '../../utils/geoUtils'

export function GlobeView() {
  const containerRef = useRef<HTMLDivElement>(null)
  const globeRef = useRef<ReturnType<typeof Globe> | null>(null)

  const { flowType, year } = useFiltersStore()
  const { setSelectedCountry } = useGlobeStore()

  // Filter flows by current year and flow type
  const filteredFlows = useMemo(
    () =>
      clampArcs(
        MOCK_FLOWS.filter(
          (f) => f.year === year && f.flow_type === flowType,
        ),
      ),
    [year, flowType],
  )

  const arcData = useMemo(
    () => buildArcData(filteredFlows, MOCK_COUNTRIES),
    [filteredFlows],
  )

  useEffect(() => {
    if (!containerRef.current) return

    const globe = Globe()(containerRef.current)
    globeRef.current = globe

    globe
      .backgroundColor('#0a0a0f')
      .globeImageUrl('//unpkg.com/three-globe/example/img/earth-night.jpg')
      .atmosphereColor('#3a86ff')
      .atmosphereAltitude(0.15)
      .pointsData(MOCK_COUNTRIES)
      .onPointClick((d) => setSelectedCountry((d as Country).iso3))

    Object.assign(globe, pointGlobeProps)
    Object.assign(globe, arcGlobeProps)

    return () => {
      globe._destructor?.()
    }
  }, [setSelectedCountry])

  // Update arcs reactively
  useEffect(() => {
    globeRef.current?.arcsData(arcData)
  }, [arcData])

  return (
    <div
      ref={containerRef}
      className="w-full h-full"
      style={{ background: '#0a0a0f' }}
    />
  )
}
```

- [ ] **Step 2: Create minimal App.tsx to render the globe**

`frontend/src/App.tsx`:
```typescript
import { GlobeView } from './components/Globe/GlobeView'

export default function App() {
  return (
    <div className="w-screen h-screen" style={{ background: '#0a0a0f' }}>
      <GlobeView />
    </div>
  )
}
```

- [ ] **Step 3: Update src/main.tsx to import CSS**

`frontend/src/main.tsx`:
```typescript
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
```

- [ ] **Step 4: Run the dev server and verify globe renders**

```bash
cd frontend && npm run dev
```
Open http://localhost:5173 — expect: dark globe with animated blue arcs.

- [ ] **Step 5: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```
Expected: no errors

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/Globe/GlobeView.tsx frontend/src/App.tsx frontend/src/main.tsx
git commit -m "feat: Phase 1 complete — globe renders with mock FDI arcs"
```

---

## Phase 2: Controls + Side Panel

### Task 11: Navbar + FlowTypeFilter

**Files:**
- Create: `frontend/src/components/Filters/FlowTypeFilter.tsx`
- Create: `frontend/src/components/Navbar.tsx`

- [ ] **Step 1: Create FlowTypeFilter.tsx**

`frontend/src/components/Filters/FlowTypeFilter.tsx`:
```typescript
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
```

- [ ] **Step 2: Create Navbar.tsx**

`frontend/src/components/Navbar.tsx`:
```typescript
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
```

- [ ] **Step 3: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/Filters/FlowTypeFilter.tsx frontend/src/components/Navbar.tsx
git commit -m "feat: add Navbar and FlowTypeFilter"
```

---

### Task 12: YearSlider

**Files:**
- Create: `frontend/src/components/Filters/YearSlider.tsx`

- [ ] **Step 1: Create YearSlider.tsx**

`frontend/src/components/Filters/YearSlider.tsx`:
```typescript
import { useFiltersStore } from '../../store/filtersStore'

const MIN_YEAR = 2000
const MAX_YEAR = 2023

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
```

- [ ] **Step 2: Wire Navbar into App.tsx**

`frontend/src/App.tsx`:
```typescript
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
```

- [ ] **Step 3: Verify in browser — slider changes year, globe updates arcs**

```bash
cd frontend && npm run dev
```
Move slider → arcs should change.

- [ ] **Step 4: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/Filters/YearSlider.tsx frontend/src/App.tsx
git commit -m "feat: add YearSlider — globe updates on year change"
```

---

### Task 13: CountryBarChart (D3)

**Files:**
- Create: `frontend/src/components/Charts/CountryBarChart.tsx`

- [ ] **Step 1: Create CountryBarChart.tsx**

`frontend/src/components/Charts/CountryBarChart.tsx`:
```typescript
import { useEffect, useRef } from 'react'
import * as d3 from 'd3'
import { formatUSD } from '../../utils/formatters'

interface BarDatum {
  partner: string
  value_usd: number
}

interface Props {
  data: BarDatum[]
  color: string
}

export function CountryBarChart({ data, color }: Props) {
  const svgRef = useRef<SVGSVGElement>(null)

  useEffect(() => {
    if (!svgRef.current || data.length === 0) return

    const svg = d3.select(svgRef.current)
    svg.selectAll('*').remove()

    const width = 280
    const barHeight = 24
    const marginLeft = 40
    const marginRight = 80
    const height = data.length * (barHeight + 6)

    svg.attr('width', width).attr('height', height)

    const xMax = d3.max(data, (d) => d.value_usd) ?? 0
    const x = d3.scaleLinear().domain([0, xMax]).range([0, width - marginLeft - marginRight])

    const g = svg.append('g').attr('transform', `translate(${marginLeft},0)`)

    data.forEach((d, i) => {
      const y = i * (barHeight + 6)

      g.append('text')
        .attr('x', -4)
        .attr('y', y + barHeight / 2 + 4)
        .attr('text-anchor', 'end')
        .attr('fill', '#94a3b8')
        .attr('font-size', '11px')
        .text(d.partner)

      g.append('rect')
        .attr('x', 0)
        .attr('y', y)
        .attr('width', x(d.value_usd))
        .attr('height', barHeight)
        .attr('rx', 3)
        .attr('fill', color)
        .attr('opacity', 0.8)

      g.append('text')
        .attr('x', x(d.value_usd) + 6)
        .attr('y', y + barHeight / 2 + 4)
        .attr('fill', '#e2e8f0')
        .attr('font-size', '10px')
        .attr('font-family', 'JetBrains Mono, monospace')
        .text(formatUSD(d.value_usd))
    })
  }, [data, color])

  return <svg ref={svgRef} />
}
```

- [ ] **Step 2: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/Charts/CountryBarChart.tsx
git commit -m "feat: add CountryBarChart (D3 horizontal bar chart)"
```

---

### Task 14: CountryPanel + FlowDetails

**Files:**
- Create: `frontend/src/components/Panels/CountryPanel.tsx`
- Create: `frontend/src/components/Panels/FlowDetails.tsx`

- [ ] **Step 1: Create FlowDetails.tsx**

`frontend/src/components/Panels/FlowDetails.tsx`:
```typescript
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
```

- [ ] **Step 2: Create CountryPanel.tsx**

`frontend/src/components/Panels/CountryPanel.tsx`:
```typescript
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
```

- [ ] **Step 3: Wire CountryPanel into App.tsx**

`frontend/src/App.tsx`:
```typescript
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
```

- [ ] **Step 4: Verify in browser — click a country dot → panel slides in**

```bash
cd frontend && npm run dev
```
Click a white dot → panel should slide in from the right with country name and top partners chart.

- [ ] **Step 5: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/Panels/ frontend/src/App.tsx
git commit -m "feat: Phase 2 complete — country panel with D3 chart and flow details"
```

---

## Phase 3: Data Pipeline + Backend + Frontend Connection

### Task 15: Synthetic data generator

**Files:**
- Create: `data-pipeline/generate_synthetic.py`

- [ ] **Step 1: Create virtual environment and install deps**

```bash
cd /path/to/MGFF
python -m venv backend/venv
source backend/venv/bin/activate
pip install pandas pyarrow numpy
```

- [ ] **Step 2: Create generate_synthetic.py**

`data-pipeline/generate_synthetic.py`:
```python
"""
Generates synthetic financial flows data and writes Parquet files
to backend/data/processed/.
"""
import os
import numpy as np
import pandas as pd
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "backend" / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

COUNTRIES = [
    ("USA","United States","Estados Unidos","North America",38.9,-77.0,"🇺🇸"),
    ("CHN","China","China","East Asia",39.9,116.4,"🇨🇳"),
    ("DEU","Germany","Alemania","Europe",52.5,13.4,"🇩🇪"),
    ("GBR","United Kingdom","Reino Unido","Europe",51.5,-0.1,"🇬🇧"),
    ("JPN","Japan","Japón","East Asia",35.7,139.7,"🇯🇵"),
    ("FRA","France","Francia","Europe",48.9,2.3,"🇫🇷"),
    ("CAN","Canada","Canadá","North America",45.4,-75.7,"🇨🇦"),
    ("AUS","Australia","Australia","Oceania",-35.3,149.1,"🇦🇺"),
    ("BRA","Brazil","Brasil","South America",-15.8,-47.9,"🇧🇷"),
    ("IND","India","India","South Asia",28.6,77.2,"🇮🇳"),
    ("KOR","South Korea","Corea del Sur","East Asia",37.6,127.0,"🇰🇷"),
    ("NLD","Netherlands","Países Bajos","Europe",52.4,4.9,"🇳🇱"),
    ("ESP","Spain","España","Europe",40.4,-3.7,"🇪🇸"),
    ("CHE","Switzerland","Suiza","Europe",46.9,7.4,"🇨🇭"),
    ("SGP","Singapore","Singapur","Southeast Asia",1.3,103.8,"🇸🇬"),
    ("RUS","Russia","Rusia","Europe",55.8,37.6,"🇷🇺"),
    ("MEX","Mexico","México","Latin America",19.4,-99.1,"🇲🇽"),
    ("SAU","Saudi Arabia","Arabia Saudita","Middle East",24.7,46.7,"🇸🇦"),
    ("ZAF","South Africa","Sudáfrica","Africa",-25.7,28.2,"🇿🇦"),
    ("NGA","Nigeria","Nigeria","Africa",9.1,7.5,"🇳🇬"),
    ("ARG","Argentina","Argentina","South America",-34.6,-58.4,"🇦🇷"),
    ("CHL","Chile","Chile","South America",-33.5,-70.6,"🇨🇱"),
    ("COL","Colombia","Colombia","South America",4.7,-74.1,"🇨🇴"),
    ("IDN","Indonesia","Indonesia","Southeast Asia",-6.2,106.8,"🇮🇩"),
    ("TUR","Turkey","Turquía","Europe",39.9,32.9,"🇹🇷"),
    ("POL","Poland","Polonia","Europe",52.2,21.0,"🇵🇱"),
    ("SWE","Sweden","Suecia","Europe",59.3,18.1,"🇸🇪"),
    ("ARE","UAE","Emiratos Árabes","Middle East",24.5,54.4,"🇦🇪"),
    ("EGY","Egypt","Egipto","Africa",30.1,31.2,"🇪🇬"),
    ("VNM","Vietnam","Vietnam","Southeast Asia",21.0,105.8,"🇻🇳"),
]

# (source, target, base_value_millions, flow_type)
CORRIDORS = [
    ("USA","GBR",8000,"FDI"), ("USA","CAN",12000,"FDI"), ("USA","DEU",5000,"FDI"),
    ("USA","JPN",4000,"FDI"), ("USA","NLD",6000,"FDI"), ("USA","CHN",3000,"FDI"),
    ("USA","AUS",2500,"FDI"), ("USA","FRA",3500,"FDI"), ("USA","CHE",4500,"FDI"),
    ("USA","SGP",2000,"FDI"), ("USA","BRA",2000,"FDI"), ("USA","MEX",3000,"FDI"),
    ("CHN","USA",1500,"FDI"), ("CHN","BRA",1800,"FDI"), ("CHN","ARG",800,"FDI"),
    ("CHN","ZAF",600,"FDI"), ("CHN","NGA",500,"FDI"), ("CHN","AUS",1200,"FDI"),
    ("CHN","EGY",700,"FDI"), ("CHN","VNM",900,"FDI"), ("CHN","IDN",1100,"FDI"),
    ("DEU","USA",6000,"FDI"), ("DEU","GBR",3000,"FDI"), ("DEU","FRA",2500,"FDI"),
    ("DEU","POL",1800,"FDI"), ("DEU","CHN",2200,"FDI"), ("DEU","ESP",1500,"FDI"),
    ("GBR","USA",7000,"FDI"), ("GBR","DEU",2800,"FDI"), ("GBR","NLD",3200,"FDI"),
    ("GBR","IND",1500,"FDI"), ("GBR","AUS",2000,"FDI"), ("GBR","SGP",1200,"FDI"),
    ("JPN","USA",5000,"FDI"), ("JPN","CHN",2000,"FDI"), ("JPN","AUS",1500,"FDI"),
    ("JPN","IND",1200,"FDI"), ("JPN","VNM",1800,"FDI"), ("JPN","IDN",1400,"FDI"),
    ("NLD","USA",5500,"FDI"), ("NLD","DEU",2000,"FDI"), ("NLD","GBR",3000,"FDI"),
    ("SGP","IND",2000,"FDI"), ("SGP","IDN",1200,"FDI"), ("SGP","VNM",800,"FDI"),
    ("SAU","USA",1500,"FDI"), ("SAU","EGY",600,"FDI"), ("SAU","ARE",800,"FDI"),
    ("AUS","USA",2200,"FDI"), ("AUS","GBR",1800,"FDI"), ("BRA","ARG",500,"FDI"),
]

rng = np.random.default_rng(42)

def generate_flows():
    rows = []
    for i, (src, tgt, base, ftype) in enumerate(CORRIDORS):
        for year in range(2000, 2024):
            year_factor = 1 + (year - 2000) * 0.04
            noise = 0.7 + rng.random() * 0.6
            value = max(10.0, round(base * year_factor * noise, 1))
            rows.append({
                "flow_id": f"f{i}_{year}",
                "source_country": src,
                "target_country": tgt,
                "year": year,
                "value_usd": value,
                "flow_type": ftype,
            })
    return pd.DataFrame(rows)

def generate_countries():
    return pd.DataFrame(
        COUNTRIES,
        columns=["iso3", "name", "name_es", "region", "lat", "lon", "flag_emoji"],
    )

if __name__ == "__main__":
    flows_df = generate_flows()
    countries_df = generate_countries()

    flows_path = OUTPUT_DIR / "flows.parquet"
    countries_path = OUTPUT_DIR / "countries.parquet"

    flows_df.to_parquet(flows_path, index=False)
    countries_df.to_parquet(countries_path, index=False)

    print(f"✓ flows.parquet: {len(flows_df)} rows → {flows_path}")
    print(f"✓ countries.parquet: {len(countries_df)} rows → {countries_path}")
```

- [ ] **Step 3: Run and verify output**

```bash
cd /path/to/MGFF
source backend/venv/bin/activate
python data-pipeline/generate_synthetic.py
```
Expected:
```
✓ flows.parquet: 1200 rows → backend/data/processed/flows.parquet
✓ countries.parquet: 30 rows → backend/data/processed/countries.parquet
```

- [ ] **Step 4: Commit**

```bash
git add data-pipeline/generate_synthetic.py
git commit -m "feat: add synthetic data generator (1200 FDI flows, 30 countries)"
```

---

### Task 16: Backend — FastAPI + services

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `backend/services/db.py`
- Create: `backend/services/cache.py`
- Create: `backend/main.py`

- [ ] **Step 1: Create requirements.txt**

`backend/requirements.txt`:
```
fastapi==0.115.0
uvicorn[standard]==0.30.0
duckdb==1.1.0
pandas==2.2.0
pyarrow==17.0.0
python-dotenv==1.0.1
cachetools==5.5.0
pytest==8.3.0
httpx==0.27.0
```

- [ ] **Step 2: Install requirements**

```bash
source backend/venv/bin/activate
pip install -r backend/requirements.txt
```

- [ ] **Step 3: Create .env.example**

`backend/.env.example`:
```
FLOWS_PATH=./data/processed/flows.parquet
COUNTRIES_PATH=./data/processed/countries.parquet
ALLOWED_ORIGINS=http://localhost:5173
```

- [ ] **Step 4: Create services/db.py**

`backend/services/db.py`:
```python
import os
import duckdb
from pathlib import Path

_conn: duckdb.DuckDBPyConnection | None = None

def get_connection() -> duckdb.DuckDBPyConnection:
    global _conn
    if _conn is None:
        _conn = duckdb.connect(database=":memory:")
        flows_path = os.getenv("FLOWS_PATH", "./data/processed/flows.parquet")
        countries_path = os.getenv("COUNTRIES_PATH", "./data/processed/countries.parquet")
        _conn.execute(
            f"CREATE VIEW flows AS SELECT * FROM read_parquet('{flows_path}')"
        )
        _conn.execute(
            f"CREATE VIEW countries AS SELECT * FROM read_parquet('{countries_path}')"
        )
    return _conn

def query(sql: str, params: list | None = None) -> list[dict]:
    conn = get_connection()
    if params:
        result = conn.execute(sql, params).fetchdf()
    else:
        result = conn.execute(sql).fetchdf()
    return result.to_dict(orient="records")
```

- [ ] **Step 5: Create services/cache.py**

`backend/services/cache.py`:
```python
import hashlib
import json
from cachetools import TTLCache

_cache: TTLCache = TTLCache(maxsize=256, ttl=300)  # 5 minutes

def cache_key(*args, **kwargs) -> str:
    data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True)
    return hashlib.md5(data.encode()).hexdigest()

def get(key: str):
    return _cache.get(key)

def set(key: str, value) -> None:
    _cache[key] = value
```

- [ ] **Step 6: Create main.py**

`backend/main.py`:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Financial Flows API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

from routers import flows, countries  # noqa: E402
app.include_router(flows.router, prefix="/api")
app.include_router(countries.router, prefix="/api")

@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 7: Verify server starts**

```bash
cd backend && source venv/bin/activate
uvicorn main:app --reload --port 8000
```
Expected: server starts, no import errors.

- [ ] **Step 8: Commit**

```bash
git add backend/requirements.txt backend/.env.example backend/services/ backend/main.py
git commit -m "feat: add FastAPI app with DuckDB service and TTL cache"
```

---

### Task 17: Backend routers

**Files:**
- Create: `backend/routers/__init__.py`
- Create: `backend/routers/flows.py`
- Create: `backend/routers/countries.py`

- [ ] **Step 1: Create routers/__init__.py**

```bash
touch backend/routers/__init__.py
```

- [ ] **Step 2: Create routers/flows.py**

`backend/routers/flows.py`:
```python
from fastapi import APIRouter, Query
from typing import Optional
from services import db, cache

router = APIRouter()

@router.get("/flows")
def get_flows(
    flow_type: Optional[str] = Query(None),
    year_from: Optional[int] = Query(None),
    year_to: Optional[int] = Query(None),
    source: Optional[str] = Query(None),
    target: Optional[str] = Query(None),
    limit: int = Query(500, le=2000),
):
    key = cache.cache_key("flows", flow_type, year_from, year_to, source, target, limit)
    cached = cache.get(key)
    if cached is not None:
        return cached

    conditions = []
    params = []
    if flow_type:
        conditions.append("flow_type = ?")
        params.append(flow_type)
    if year_from:
        conditions.append("year >= ?")
        params.append(year_from)
    if year_to:
        conditions.append("year <= ?")
        params.append(year_to)
    if source:
        conditions.append("source_country = ?")
        params.append(source)
    if target:
        conditions.append("target_country = ?")
        params.append(target)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    flows = db.query(
        f"SELECT flow_id, source_country AS source, target_country AS target, year, value_usd, flow_type "
        f"FROM flows {where} ORDER BY value_usd DESC LIMIT ?",
        params + [limit],
    )

    year_range = db.query("SELECT MIN(year) AS min_year, MAX(year) AS max_year FROM flows")[0]

    result = {
        "flows": flows,
        "total": len(flows),
        "metadata": {"year_range": [year_range["min_year"], year_range["max_year"]]},
    }
    cache.set(key, result)
    return result
```

- [ ] **Step 3: Create routers/countries.py**

`backend/routers/countries.py`:
```python
from fastapi import APIRouter, Query
from typing import Optional
from services import db, cache

router = APIRouter()

@router.get("/countries/{iso3}")
def get_country(iso3: str, flow_type: Optional[str] = Query("FDI")):
    key = cache.cache_key("country", iso3, flow_type)
    cached = cache.get(key)
    if cached is not None:
        return cached

    countries = db.query("SELECT * FROM countries WHERE iso3 = ?", [iso3])
    if not countries:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Country {iso3} not found")

    country = countries[0]

    # Top 5 partners by total value across all years for given flow_type
    partners = db.query(
        """
        SELECT
            CASE WHEN source_country = ? THEN target_country ELSE source_country END AS partner,
            SUM(value_usd) AS total_value
        FROM flows
        WHERE (source_country = ? OR target_country = ?) AND flow_type = ?
        GROUP BY partner
        ORDER BY total_value DESC
        LIMIT 5
        """,
        [iso3, iso3, iso3, flow_type],
    )

    inbound = db.query(
        "SELECT SUM(value_usd) AS total FROM flows WHERE target_country = ? AND flow_type = ?",
        [iso3, flow_type],
    )
    outbound = db.query(
        "SELECT SUM(value_usd) AS total FROM flows WHERE source_country = ? AND flow_type = ?",
        [iso3, flow_type],
    )

    result = {
        **country,
        "summary": {
            "top_partners": [p["partner"] for p in partners],
            "top_flow_type": flow_type,
            "total_inbound_usd": inbound[0]["total"] or 0,
            "total_outbound_usd": outbound[0]["total"] or 0,
        },
    }
    cache.set(key, result)
    return result
```

- [ ] **Step 4: Verify endpoints work**

```bash
cd backend && uvicorn main:app --reload --port 8000
# In another terminal:
curl "http://localhost:8000/api/flows?flow_type=FDI&year_from=2020&limit=5"
curl "http://localhost:8000/api/countries/USA"
```
Expected: JSON responses with data.

- [ ] **Step 5: Commit**

```bash
git add backend/routers/
git commit -m "feat: add /api/flows and /api/countries routers"
```

---

### Task 18: Backend smoke tests

**Files:**
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_smoke.py`

- [ ] **Step 1: Create test files**

```bash
touch backend/tests/__init__.py
```

`backend/tests/test_smoke.py`:
```python
import pytest
from fastapi.testclient import TestClient
import os
import sys

# Ensure backend/ is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Point to test data
os.environ["FLOWS_PATH"] = os.path.join(
    os.path.dirname(__file__), "../../backend/data/processed/flows.parquet"
)
os.environ["COUNTRIES_PATH"] = os.path.join(
    os.path.dirname(__file__), "../../backend/data/processed/countries.parquet"
)

from main import app  # noqa: E402

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_flows_returns_200():
    response = client.get("/api/flows")
    assert response.status_code == 200
    data = response.json()
    assert "flows" in data
    assert "total" in data
    assert "metadata" in data
    assert len(data["metadata"]["year_range"]) == 2


def test_flows_filter_by_type():
    response = client.get("/api/flows?flow_type=FDI&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert all(f["flow_type"] == "FDI" for f in data["flows"])


def test_country_usa_returns_200():
    response = client.get("/api/countries/USA")
    assert response.status_code == 200
    data = response.json()
    assert data["iso3"] == "USA"
    assert "summary" in data
    assert len(data["summary"]["top_partners"]) > 0


def test_country_not_found():
    response = client.get("/api/countries/ZZZ")
    assert response.status_code == 404
```

- [ ] **Step 2: Run tests**

```bash
cd backend && source venv/bin/activate
python -m pytest tests/test_smoke.py -v
```
Expected: all 5 tests PASS

- [ ] **Step 3: Commit**

```bash
git add backend/tests/
git commit -m "test: add backend smoke tests (5 passing)"
```

---

### Task 19: Frontend hooks (React Query)

**Files:**
- Create: `frontend/src/hooks/useFlows.ts`
- Create: `frontend/src/hooks/useCountry.ts`

- [ ] **Step 1: Create useFlows.ts**

`frontend/src/hooks/useFlows.ts`:
```typescript
import { useQuery } from '@tanstack/react-query'
import { useFiltersStore } from '../store/filtersStore'
import type { FlowsResponse } from '../types'

const API_BASE = 'http://localhost:8000'

export function useFlows() {
  const { flowType, year } = useFiltersStore()

  return useQuery<FlowsResponse>({
    queryKey: ['flows', flowType, year],
    queryFn: async () => {
      const params = new URLSearchParams({
        flow_type: flowType,
        year_from: String(year),
        year_to: String(year),
        limit: '500',
      })
      const res = await fetch(`${API_BASE}/api/flows?${params}`)
      if (!res.ok) throw new Error('Failed to fetch flows')
      return res.json() as Promise<FlowsResponse>
    },
    staleTime: 5 * 60 * 1000, // 5 min
    retry: 2,
  })
}
```

- [ ] **Step 2: Create useCountry.ts**

`frontend/src/hooks/useCountry.ts`:
```typescript
import { useQuery } from '@tanstack/react-query'
import { useGlobeStore } from '../store/globeStore'
import { useFiltersStore } from '../store/filtersStore'
import type { CountryDetail } from '../types'

const API_BASE = 'http://localhost:8000'

export function useCountry() {
  const { selectedCountry } = useGlobeStore()
  const { flowType } = useFiltersStore()

  return useQuery<CountryDetail>({
    queryKey: ['country', selectedCountry, flowType],
    queryFn: async () => {
      const res = await fetch(
        `${API_BASE}/api/countries/${selectedCountry}?flow_type=${flowType}`,
      )
      if (!res.ok) throw new Error('Failed to fetch country')
      return res.json() as Promise<CountryDetail>
    },
    enabled: !!selectedCountry,
    staleTime: 5 * 60 * 1000,
    retry: 2,
  })
}
```

- [ ] **Step 3: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/hooks/
git commit -m "feat: add useFlows and useCountry hooks (React Query)"
```

---

### Task 20: Wire React Query + remove mock data

**Files:**
- Modify: `frontend/src/main.tsx`
- Modify: `frontend/src/components/Globe/GlobeView.tsx`
- Modify: `frontend/src/components/Panels/CountryPanel.tsx`
- Delete: `frontend/src/data/mockFlows.ts` (after wiring complete)

- [ ] **Step 1: Add QueryClientProvider to main.tsx**

`frontend/src/main.tsx`:
```typescript
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import './index.css'
import App from './App'

const queryClient = new QueryClient()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)
```

- [ ] **Step 2: Update GlobeView to use useFlows**

Replace `frontend/src/components/Globe/GlobeView.tsx` with:
```typescript
import { useMemo, useRef, useEffect } from 'react'
import Globe from 'globe.gl'
import type { Country } from '../../types'
import { useGlobeStore } from '../../store/globeStore'
import { useFlows } from '../../hooks/useFlows'
import { MOCK_COUNTRIES } from '../../data/mockCountries'
import { buildArcData, arcGlobeProps } from './arcConfig'
import { pointGlobeProps } from './pointConfig'
import { clampArcs } from '../../utils/geoUtils'

export function GlobeView() {
  const containerRef = useRef<HTMLDivElement>(null)
  const globeRef = useRef<ReturnType<typeof Globe> | null>(null)
  const { setSelectedCountry } = useGlobeStore()
  const { data } = useFlows()

  const arcData = useMemo(() => {
    if (!data?.flows) return []
    return buildArcData(clampArcs(data.flows), MOCK_COUNTRIES)
  }, [data])

  useEffect(() => {
    if (!containerRef.current) return
    const globe = Globe()(containerRef.current)
    globeRef.current = globe

    globe
      .backgroundColor('#0a0a0f')
      .globeImageUrl('//unpkg.com/three-globe/example/img/earth-night.jpg')
      .atmosphereColor('#3a86ff')
      .atmosphereAltitude(0.15)
      .pointsData(MOCK_COUNTRIES)
      .onPointClick((d) => setSelectedCountry((d as Country).iso3))

    Object.assign(globe, pointGlobeProps)
    Object.assign(globe, arcGlobeProps)

    return () => { globe._destructor?.() }
  }, [setSelectedCountry])

  useEffect(() => {
    globeRef.current?.arcsData(arcData)
  }, [arcData])

  return (
    <div ref={containerRef} className="w-full h-full" style={{ background: '#0a0a0f' }} />
  )
}
```

- [ ] **Step 3: Extract countries to a separate file**

Create `frontend/src/data/mockCountries.ts`:
```typescript
import type { Country } from '../types'

export const MOCK_COUNTRIES: Country[] = [
  { iso3: 'USA', name: 'United States', name_es: 'Estados Unidos', region: 'North America', lat: 38.9, lon: -77.0, flag_emoji: '🇺🇸' },
  { iso3: 'CHN', name: 'China', name_es: 'China', region: 'East Asia', lat: 39.9, lon: 116.4, flag_emoji: '🇨🇳' },
  { iso3: 'DEU', name: 'Germany', name_es: 'Alemania', region: 'Europe', lat: 52.5, lon: 13.4, flag_emoji: '🇩🇪' },
  { iso3: 'GBR', name: 'United Kingdom', name_es: 'Reino Unido', region: 'Europe', lat: 51.5, lon: -0.1, flag_emoji: '🇬🇧' },
  { iso3: 'JPN', name: 'Japan', name_es: 'Japón', region: 'East Asia', lat: 35.7, lon: 139.7, flag_emoji: '🇯🇵' },
  { iso3: 'FRA', name: 'France', name_es: 'Francia', region: 'Europe', lat: 48.9, lon: 2.3, flag_emoji: '🇫🇷' },
  { iso3: 'CAN', name: 'Canada', name_es: 'Canadá', region: 'North America', lat: 45.4, lon: -75.7, flag_emoji: '🇨🇦' },
  { iso3: 'AUS', name: 'Australia', name_es: 'Australia', region: 'Oceania', lat: -35.3, lon: 149.1, flag_emoji: '🇦🇺' },
  { iso3: 'BRA', name: 'Brazil', name_es: 'Brasil', region: 'South America', lat: -15.8, lon: -47.9, flag_emoji: '🇧🇷' },
  { iso3: 'IND', name: 'India', name_es: 'India', region: 'South Asia', lat: 28.6, lon: 77.2, flag_emoji: '🇮🇳' },
  { iso3: 'KOR', name: 'South Korea', name_es: 'Corea del Sur', region: 'East Asia', lat: 37.6, lon: 127.0, flag_emoji: '🇰🇷' },
  { iso3: 'NLD', name: 'Netherlands', name_es: 'Países Bajos', region: 'Europe', lat: 52.4, lon: 4.9, flag_emoji: '🇳🇱' },
  { iso3: 'ESP', name: 'Spain', name_es: 'España', region: 'Europe', lat: 40.4, lon: -3.7, flag_emoji: '🇪🇸' },
  { iso3: 'CHE', name: 'Switzerland', name_es: 'Suiza', region: 'Europe', lat: 46.9, lon: 7.4, flag_emoji: '🇨🇭' },
  { iso3: 'SGP', name: 'Singapore', name_es: 'Singapur', region: 'Southeast Asia', lat: 1.3, lon: 103.8, flag_emoji: '🇸🇬' },
  { iso3: 'RUS', name: 'Russia', name_es: 'Rusia', region: 'Europe', lat: 55.8, lon: 37.6, flag_emoji: '🇷🇺' },
  { iso3: 'MEX', name: 'Mexico', name_es: 'México', region: 'Latin America', lat: 19.4, lon: -99.1, flag_emoji: '🇲🇽' },
  { iso3: 'SAU', name: 'Saudi Arabia', name_es: 'Arabia Saudita', region: 'Middle East', lat: 24.7, lon: 46.7, flag_emoji: '🇸🇦' },
  { iso3: 'ZAF', name: 'South Africa', name_es: 'Sudáfrica', region: 'Africa', lat: -25.7, lon: 28.2, flag_emoji: '🇿🇦' },
  { iso3: 'NGA', name: 'Nigeria', name_es: 'Nigeria', region: 'Africa', lat: 9.1, lon: 7.5, flag_emoji: '🇳🇬' },
  { iso3: 'ARG', name: 'Argentina', name_es: 'Argentina', region: 'South America', lat: -34.6, lon: -58.4, flag_emoji: '🇦🇷' },
  { iso3: 'CHL', name: 'Chile', name_es: 'Chile', region: 'South America', lat: -33.5, lon: -70.6, flag_emoji: '🇨🇱' },
  { iso3: 'COL', name: 'Colombia', name_es: 'Colombia', region: 'South America', lat: 4.7, lon: -74.1, flag_emoji: '🇨🇴' },
  { iso3: 'IDN', name: 'Indonesia', name_es: 'Indonesia', region: 'Southeast Asia', lat: -6.2, lon: 106.8, flag_emoji: '🇮🇩' },
  { iso3: 'TUR', name: 'Turkey', name_es: 'Turquía', region: 'Europe', lat: 39.9, lon: 32.9, flag_emoji: '🇹🇷' },
  { iso3: 'POL', name: 'Poland', name_es: 'Polonia', region: 'Europe', lat: 52.2, lon: 21.0, flag_emoji: '🇵🇱' },
  { iso3: 'SWE', name: 'Sweden', name_es: 'Suecia', region: 'Europe', lat: 59.3, lon: 18.1, flag_emoji: '🇸🇪' },
  { iso3: 'ARE', name: 'UAE', name_es: 'Emiratos Árabes', region: 'Middle East', lat: 24.5, lon: 54.4, flag_emoji: '🇦🇪' },
  { iso3: 'EGY', name: 'Egypt', name_es: 'Egipto', region: 'Africa', lat: 30.1, lon: 31.2, flag_emoji: '🇪🇬' },
  { iso3: 'VNM', name: 'Vietnam', name_es: 'Vietnam', region: 'Southeast Asia', lat: 21.0, lon: 105.8, flag_emoji: '🇻🇳' },
]
```

- [ ] **Step 4: Update CountryPanel to use useCountry**

Replace `frontend/src/components/Panels/CountryPanel.tsx` with:
```typescript
import { motion, AnimatePresence } from 'framer-motion'
import { useGlobeStore } from '../../store/globeStore'
import { useFiltersStore } from '../../store/filtersStore'
import { useCountry } from '../../hooks/useCountry'
import { MOCK_COUNTRIES } from '../../data/mockCountries'
import { CountryBarChart } from '../Charts/CountryBarChart'
import { FlowDetails } from './FlowDetails'
import { getFlowColor } from '../../utils/colorScale'
import { formatUSD } from '../../utils/formatters'

export function CountryPanel() {
  const { selectedCountry, setSelectedCountry } = useGlobeStore()
  const { flowType } = useFiltersStore()
  const { data: countryDetail, isLoading, isError } = useCountry()

  const country = MOCK_COUNTRIES.find((c) => c.iso3 === selectedCountry)

  const topPartners = countryDetail?.summary.top_partners.map((iso3) => {
    // Approximate value for chart display — use total_inbound / partner count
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
```

- [ ] **Step 5: Delete mockFlows.ts**

```bash
rm frontend/src/data/mockFlows.ts
```

- [ ] **Step 6: Verify TypeScript**

```bash
cd frontend && npx tsc --noEmit
```

- [ ] **Step 7: Run full test suite**

```bash
# Backend
cd backend && python -m pytest tests/ -v

# Frontend
cd frontend && npx vitest run
```
Expected: all tests pass

- [ ] **Step 8: Smoke test full stack**

With backend running (`uvicorn main:app --reload --port 8000`) and frontend dev server running, verify:
- Globe loads with arcs from real DuckDB data
- Changing year/type updates arcs (via React Query)
- Clicking a country shows panel with data from `/api/countries/{iso3}`

- [ ] **Step 9: Final TypeScript check**

```bash
cd frontend && npx tsc --noEmit
```
Expected: zero errors

- [ ] **Step 10: Commit**

```bash
git add frontend/src/
git commit -m "feat: Phase 3 complete — frontend connected to FastAPI+DuckDB backend"
```

---

## Final Verification

- [ ] Run `cd frontend && npx tsc --noEmit` — expect zero errors
- [ ] Run `cd frontend && npx vitest run` — expect all tests pass
- [ ] Run `cd backend && python -m pytest tests/ -v` — expect all tests pass
- [ ] Start full stack with `npm run dev` (from root after `npm run generate`)
- [ ] Verify globe loads in < 3s
- [ ] Verify year slider updates arcs in < 500ms
- [ ] Verify clicking a country opens side panel
- [ ] Verify flow type filter switches arc colors

```bash
git tag mvp-complete
git push origin main --tags
```
