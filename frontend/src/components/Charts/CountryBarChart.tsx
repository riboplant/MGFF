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
