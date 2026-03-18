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

3. **Start development server**
   ```bash
   npm run dev
   ```

4. **Run tests**
   ```bash
   npm test
   cd data-pipeline && python -m pytest tests/ -v
   ```
