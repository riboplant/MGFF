export function formatUSD(millions: number): string {
  const rounded = Math.round(millions)
  if (rounded >= 10000) {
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
