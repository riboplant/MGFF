# MGFF - Mapa Global de Flujos Financieros

## Getting Started

1. **Install dependencies**
   ```bash
   npm install
   pip install -r backend/requirements.txt
   ```

2. **Generate data** (fetches from APIs — first run takes ~10 min)
   ```bash
   npm run generate
   ```
   Cached responses are reused on subsequent runs (7-day TTL in `data-pipeline/cache/`).

   Note: KNOMAD remittance snapshot URLs may redirect to HTML pages.
   In that case the pipeline automatically falls back to a modeled bilateral
   remittance dataset built from World Bank inflow/outflow indicators
   (`BX.TRF.PWKR.CD.DT`, `BM.TRF.PWKR.CD.DT`) for 1990-2024.

   Useful environment variables during development:
   ```bash
   # Limit trade fetch to N reporter countries
   PIPELINE_MAX_REPORTERS=25 npm run generate

   # Or set an explicit reporter list (ISO2)
   PIPELINE_TRADE_REPORTERS=US,DE,FR,GB,JP npm run generate

   # If IMF DOTS is unavailable from your network, fallback to UN Comtrade
   # (requires subscription key from https://comtradeapi.un.org/)
   COMTRADE_SUBSCRIPTION_KEY=your_key_here TRADE_COMTRADE_YEARS=2021,2022,2023 npm run generate

   # Free fallback without API key: CEPII BACI bulk trade (latest years only)
   # Defaults to 2022,2023,2024 if trade sources above return empty.
   TRADE_BACI_YEARS=2022 npm run generate

   # Full historical trade attempt (large download, HS92 + HS22 archives):
   # may take substantial disk/time and depends on year availability in CEPII release.
   TRADE_BACI_YEARS=1990,1991,1992,1993,1994,1995,1996,1997,1998,1999,2000,2001,2002,2003,2004,2005,2006,2007,2008,2009,2010,2011,2012,2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024 npm run generate

   # Short forms supported:
   TRADE_BACI_YEARS=ALL npm run generate
   TRADE_BACI_YEARS=2010-2024 npm run generate

   # Aliases also supported:
   # COMTRADE_PRIMARY_KEY / OCP_APIM_SUBSCRIPTION_KEY
   # COMTRADE_YEARS / COMTRADE_YEAR
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```

4. **Run tests**
   ```bash
   npm test
   cd data-pipeline && python -m pytest tests/ -v
   ```
