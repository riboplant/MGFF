# 🌎 Proyecto: Mapa Global de Flujos Financieros

## Resumen ejecutivo

Quiero construir una aplicación web interactiva que visualice flujos financieros globales sobre un **globo 3D** animado. El usuario puede explorar cómo fluye el dinero entre países (inversión extranjera, remesas, deuda soberana, comercio), filtrar por tipo de flujo, navegar en el tiempo, y consultar datos mediante lenguaje natural con IA.

El objetivo es que sea visualmente impactante —estilo Bloomberg o Financial Times— y técnicamente sólido. No es un juguete: quiero que sea deployable y extensible.

---

## Stack tecnológico definido

| Capa | Tecnología | Notas |
|---|---|---|
| Framework frontend | **React 18 + Vite** | Con TypeScript obligatorio |
| Globo 3D | **globe.gl** (wrapper de Three.js) | Librería específica para globos, mucho más rápido que hacerlo desde cero con Three.js puro |
| Visualizaciones 2D | **D3.js** | Para gráficos de barras, líneas de tiempo, rankings |
| Estilos | **Tailwind CSS** | Dark mode por defecto |
| Animaciones UI | **Framer Motion** | Para paneles, modales, transiciones |
| Backend / API | **FastAPI (Python)** | Sirve los datos procesados al frontend |
| Base de datos | **DuckDB** | Ideal para queries analíticos sobre archivos Parquet/CSV |
| IA / Chat | **Anthropic Claude API** (claude-sonnet) | Para el asistente de lenguaje natural |
| Deploy frontend | **Vercel** | |
| Deploy backend | **Railway** o **Render** | |

---

## Arquitectura general

```
┌─────────────────────────────────────────────────────┐
│                   FRONTEND (React)                  │
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐ │
│  │ Globo 3D │  │ Paneles  │  │  Chat IA (Claude) │ │
│  │ globe.gl │  │ D3 charts│  │  Anthropic API    │ │
│  └──────────┘  └──────────┘  └───────────────────┘ │
│         │            │                │             │
│         └────────────┴────────────────┘             │
│                       │                             │
│              React Query / Zustand                  │
└───────────────────────┼─────────────────────────────┘
                        │ HTTP / REST
┌───────────────────────┼─────────────────────────────┐
│              BACKEND (FastAPI)                      │
│                                                     │
│  /api/flows        → datos de flujos filtrados      │
│  /api/countries    → metadata de países             │
│  /api/summary/:id  → resumen de un país             │
│  /api/chat         → proxy al LLM con contexto      │
│                                                     │
│              DuckDB (queries sobre Parquet)         │
└─────────────────────────────────────────────────────┘
```

---

## Estructura de carpetas esperada

```
financial-flows/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Globe/
│   │   │   │   ├── GlobeView.tsx         ← componente principal del globo
│   │   │   │   ├── ArcLayer.tsx          ← arcos animados entre países
│   │   │   │   ├── CountryMarker.tsx     ← marcadores sobre países
│   │   │   │   └── GlobeControls.tsx     ← controles de cámara/rotación
│   │   │   ├── Panels/
│   │   │   │   ├── CountryPanel.tsx      ← panel lateral al clickear país
│   │   │   │   ├── FlowDetails.tsx       ← detalle de un flujo específico
│   │   │   │   └── RankingPanel.tsx      ← top países por volumen
│   │   │   ├── Filters/
│   │   │   │   ├── FlowTypeFilter.tsx    ← FDI / remesas / deuda / comercio
│   │   │   │   ├── YearSlider.tsx        ← timeline scrubber
│   │   │   │   └── RegionFilter.tsx      ← filtro por región del mundo
│   │   │   ├── Charts/
│   │   │   │   ├── FlowTimeline.tsx      ← evolución histórica (D3)
│   │   │   │   ├── CountryBarChart.tsx   ← ranking horizontal
│   │   │   │   └── HeatmapView.tsx       ← vista 2D alternativa
│   │   │   └── AI/
│   │   │       ├── ChatPanel.tsx         ← chat con el asistente
│   │   │       └── QueryBubble.tsx       ← respuesta con highlight en globo
│   │   ├── store/
│   │   │   ├── globeStore.ts             ← Zustand: estado del globo
│   │   │   ├── filtersStore.ts           ← Zustand: filtros activos
│   │   │   └── chatStore.ts             ← Zustand: historial del chat
│   │   ├── hooks/
│   │   │   ├── useFlows.ts              ← React Query para flujos
│   │   │   ├── useCountry.ts            ← datos de un país
│   │   │   └── useChat.ts               ← lógica del chat IA
│   │   ├── types/
│   │   │   └── index.ts                 ← tipos TypeScript globales
│   │   ├── utils/
│   │   │   ├── colorScale.ts            ← escalas de color para flujos
│   │   │   ├── geoUtils.ts              ← helpers de coordenadas
│   │   │   └── formatters.ts            ← formateo de números/fechas
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── backend/
│   ├── main.py                          ← app FastAPI
│   ├── routers/
│   │   ├── flows.py
│   │   ├── countries.py
│   │   └── chat.py
│   ├── services/
│   │   ├── db.py                        ← conexión y queries DuckDB
│   │   ├── ai.py                        ← integración Claude API
│   │   └── cache.py                     ← caché simple en memoria
│   ├── data/
│   │   ├── raw/                         ← CSVs descargados de fuentes
│   │   ├── processed/                   ← Parquet listos para DuckDB
│   │   └── ingest.py                    ← script de procesamiento de datos
│   ├── requirements.txt
│   └── .env.example
│
├── data-pipeline/
│   └── fetch_data.py                    ← descarga datos de APIs públicas
│
└── README.md
```

---

## Tipos de datos financieros a incluir

### 1. Inversión Extranjera Directa (FDI)
- **Fuente:** [UNCTAD FDI Statistics](https://unctadstat.unctad.org/) — descarga gratuita en CSV
- **Variables clave:** país origen, país destino, año, valor en millones USD
- **Rango temporal:** 1990–2023

### 2. Remesas
- **Fuente:** [Banco Mundial — Migration and Remittances](https://www.worldbank.org/en/topic/migrationremittances)
- **Variables clave:** país emisor, país receptor, año, monto USD
- **Rango temporal:** 2000–2023

### 3. Comercio bilateral (exportaciones/importaciones)
- **Fuente:** [COMTRADE UN](https://comtradeplus.un.org/) — API gratuita con registro
- **Variables clave:** reporter, partner, year, trade_flow (export/import), value_usd
- **Rango temporal:** 2000–2023

### 4. Deuda soberana externa
- **Fuente:** [Banco Mundial — International Debt Statistics](https://datatopics.worldbank.org/debt/)
- **Variables clave:** país deudor, acreedor, año, stock deuda USD

### Formato de datos procesados (Parquet)

```
flows.parquet
├── flow_id: string
├── source_country: string (ISO3)
├── target_country: string (ISO3)
├── year: integer
├── value_usd: float (millones)
├── flow_type: enum [FDI, REMITTANCES, TRADE_EXPORT, TRADE_IMPORT, DEBT]
└── direction: enum [inbound, outbound]

countries.parquet
├── iso3: string
├── name: string
├── name_es: string
├── region: string
├── lat: float
├── lon: float
└── flag_emoji: string
```

---

## Modelo de datos de la API

### `GET /api/flows`
```json
// Query params: flow_type, year_from, year_to, source, target, limit
{
  "flows": [
    {
      "source": "USA",
      "target": "ARG",
      "year": 2022,
      "value_usd": 1250.5,
      "flow_type": "FDI"
    }
  ],
  "total": 4823,
  "metadata": { "year_range": [1990, 2023] }
}
```

### `GET /api/countries/{iso3}`
```json
{
  "iso3": "ARG",
  "name": "Argentina",
  "region": "South America",
  "lat": -38.4161,
  "lon": -63.6167,
  "summary": {
    "total_inbound_fdi_usd": 85000,
    "total_outbound_fdi_usd": 12000,
    "top_partners": ["USA", "BRA", "ESP"],
    "top_flow_type": "FDI"
  }
}
```

### `POST /api/chat`
```json
// Request
{ "message": "¿Cuánto invirtió China en América Latina en los últimos 5 años?" }

// Response
{
  "answer": "China invirtió aproximadamente USD 48.000 millones...",
  "highlighted_flows": ["CHN->BRA", "CHN->ARG", "CHN->PER"],
  "suggested_filters": { "source": "CHN", "target_region": "LAC", "year_from": 2018 }
}
```

---

## Comportamiento del globo 3D

### Configuración base de globe.gl
```typescript
// Configuración inicial esperada del componente GlobeView
const globeConfig = {
  backgroundColor: '#0a0a0f',          // fondo casi negro
  globeImageUrl: '//unpkg.com/three-globe/example/img/earth-night.jpg',
  atmosphereColor: '#3a86ff',
  atmosphereAltitude: 0.15,
  arcsData: flows,
  arcColor: (flow) => getFlowColor(flow.flow_type),
  arcAltitude: 0.3,
  arcStroke: (flow) => Math.log(flow.value_usd) / 10,
  arcDashLength: 0.4,
  arcDashGap: 0.2,
  arcDashAnimateTime: 2000,            // ms por ciclo de animación
  pointsData: countries,
  pointColor: () => '#ffffff',
  pointAltitude: 0.01,
  pointRadius: 0.4,
  onPointClick: (country) => selectCountry(country),
}
```

### Paleta de colores por tipo de flujo
```typescript
const FLOW_COLORS = {
  FDI:            '#3a86ff',   // azul eléctrico
  REMITTANCES:    '#8338ec',   // violeta
  TRADE_EXPORT:   '#06d6a0',   // verde
  TRADE_IMPORT:   '#ffbe0b',   // amarillo dorado
  DEBT:           '#ff006e',   // rojo/rosa
}
```

---

## Funcionalidades requeridas — por prioridad

### 🔴 MVP (arrancar por acá)
1. **Globo 3D funcional** con arcos animados de FDI entre los 50 países con más flujo
2. **Filtro por tipo de flujo** (botones toggle en la UI)
3. **Panel lateral de país** al hacer click — muestra top 5 partners y un mini gráfico de barras
4. **Timeline scrubber** — año seleccionable de 2000 a 2023, el globo se actualiza
5. **Datos reales** de al menos FDI (UNCTAD) cargados en DuckDB

### 🟡 V1 (segunda iteración)
6. **Múltiples datasets** — sumar Remesas y Comercio
7. **Vista Heatmap 2D** como alternativa al globo (toggle)
8. **Ranking lateral** — top 10 países por volumen de flujo entrante/saliente
9. **Gráfico de evolución temporal** de un país seleccionado (D3 line chart)
10. **Modo "Historia animada"** — play automático que avanza los años con morphing del globo

### 🟢 V2 (features premium)
11. **Chat con IA** — input de lenguaje natural que anima el globo con la respuesta
12. **Detección de anomalías** — resaltar flujos que crecieron >200% año contra año
13. **Exportar como imagen/video** — captura del globo o grabación de la animación
14. **Comparación de países** — modo split screen con dos países

---

## Detalles de UX/UI

### Layout principal
```
┌──────────────────────────────────────────────────────────────┐
│  [Logo] FINANCIAL FLOWS    [Tipo de flujo ▼] [Año: ──●──]   │  ← Navbar
├──────────────────────────────────────────────────────────────┤
│                                                    │         │
│                                                    │ Panel   │
│              GLOBO 3D (centro)                     │ lateral │
│                                                    │ (340px) │
│                                                    │         │
├──────────────────────────────────────────────────────────────┤
│  [Chat IA input _______________________________ Enviar]      │  ← Footer
└──────────────────────────────────────────────────────────────┘
```

### Paleta de diseño
- **Background:** `#0a0a0f` (negro profundo)
- **Surface:** `#12121a` (cards y paneles)
- **Border:** `#1e1e2e` (separadores sutiles)
- **Text primario:** `#e2e8f0`
- **Text secundario:** `#64748b`
- **Accent:** `#3a86ff`
- **Font:** Inter para UI, JetBrains Mono para números

### Efectos visuales deseados
- Glassmorphism en los paneles laterales (`backdrop-blur + bg-opacity`)
- Glow sutil en los arcos del globo (CSS filter en canvas overlay)
- Números que hacen counter-up animation al cambiar de año
- Transición suave del globo al cambiar filtros (fade de arcos)

---

## Integración con Claude API (chat IA)

El asistente debe poder:
1. **Interpretar preguntas** sobre flujos financieros en lenguaje natural
2. **Responder con datos reales** (el backend hace la query a DuckDB y pasa el resultado como contexto al LLM)
3. **Devolver `highlighted_flows`** — lista de pares ISO3 que el frontend debe animar/resaltar
4. **Devolver `suggested_filters`** — objeto que el frontend aplica automáticamente a los controles

### System prompt sugerido para el chat
```
Eres un analista financiero experto en flujos de capital internacional.
Tenés acceso a datos reales de FDI, remesas, comercio y deuda soberana de 1990 a 2023.
Cuando el usuario haga una pregunta, recibirás el resultado de la query en el campo [DATA].
Respondé en español, de forma concisa (máximo 3 párrafos).
Siempre incluí en tu respuesta un campo JSON al final con:
- highlighted_flows: array de strings "ISO3->ISO3" que son relevantes
- suggested_filters: objeto con los filtros que debería activar la UI
```

---

## Instrucciones para empezar

### Paso 1: Setup del proyecto
```bash
# Frontend
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install globe.gl three d3 @types/d3 zustand @tanstack/react-query framer-motion tailwindcss

# Backend
python -m venv venv
source venv/bin/activate
pip install fastapi uvicorn duckdb anthropic pandas pyarrow python-dotenv
```

### Paso 2: Datos de ejemplo para el MVP
Antes de conectar fuentes reales, generar datos ficticios realistas para los 20 países más relevantes, en formato Parquet, para que el globo tenga algo que mostrar desde el primer momento.

### Paso 3: Variables de entorno necesarias
```env
# backend/.env
ANTHROPIC_API_KEY=sk-ant-...
DATABASE_PATH=./data/processed/flows.parquet
ALLOWED_ORIGINS=http://localhost:5173
```

---

## Criterios de éxito del MVP

- [ ] El globo carga en menos de 3 segundos
- [ ] Los arcos se animan suavemente sin drops de framerate
- [ ] Cambiar el año actualiza los arcos en menos de 500ms
- [ ] El panel de país muestra datos reales de DuckDB
- [ ] La app funciona en mobile (globo táctil)
- [ ] Sin errores de TypeScript (`tsc --noEmit` limpio)

---

## Consideraciones técnicas importantes

- **Performance del globo:** limitar los arcos visibles a **500 como máximo** en simultáneo. Si hay más datos, mostrar solo los de mayor valor. Usar `useMemo` agresivamente.
- **DuckDB en backend:** no usar ORM. Queries SQL directas sobre Parquet son extremadamente rápidas (< 50ms para agregaciones sobre millones de filas).
- **globe.gl y SSR:** globe.gl no es compatible con SSR. Si se usa Next.js en el futuro, importar con `dynamic(() => import(...), { ssr: false })`. Por ahora con Vite no hay problema.
- **CORS:** configurar FastAPI con `CORSMiddleware` para aceptar el origen del frontend.
- **Rate limiting del chat:** limitar a 10 requests/minuto por sesión para no quemar créditos de la API de Anthropic.

---

## Recursos y referencias útiles

- [globe.gl docs y ejemplos](https://globe.gl/) — ver especialmente el ejemplo "Arc Flight Paths"
- [UNCTAD data download](https://unctadstat.unctad.org/datacentre/) — sección "FDI flows"
- [Banco Mundial data API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392)
- [Referencia de colores ISO3 para países](https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes)
- [Anthropic API docs](https://docs.anthropic.com)

---

## Tono del código

- TypeScript estricto, sin `any`
- Componentes pequeños y con responsabilidad única
- Custom hooks para toda la lógica de datos
- Comentarios en inglés, mensajes de UI en español
- Los colores y constantes de diseño centralizados en `src/utils/theme.ts`

---

*Generado como briefing técnico para implementación con Claude Code.*
