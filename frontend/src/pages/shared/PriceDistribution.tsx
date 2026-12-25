import { formatCompactVnd, formatPrice } from '@/procurementFormat'
import { quantile } from './records'

type PricePoint = { id: string; value: number; label: string } & ({ href: string } | { select: () => void })

export function PriceDistribution({ points, unit = 'VND', title }: { points: PricePoint[]; unit?: string; title: string }) {
  if (!points.length) return null
  const sorted = [...points].sort((a, b) => a.value - b.value)
  const values = sorted.map(point => point.value)
  const min = values[0]
  const max = values[values.length - 1]
  const low = quantile(values, .1)
  const median = quantile(values, .5)
  const high = quantile(values, .9)
  const pct = (value: number) => max === min ? 50 : (value - min) * 100 / (max - min)
  return <figure className="price-distribution">
    <figcaption><strong>{title}</strong><small>{points.length} mẫu · {unit} · Trục từ giá nhỏ nhất đến lớn nhất</small></figcaption>
    <dl className="records-readout">
      {([['P10', low], ['Trung vị', median], ['P90', high]] as const).map(([label, value]) =>
        <div key={label}><dt>{label}</dt><dd>{formatPrice(value, unit)}</dd></div>)}
    </dl>
    <ol>{sorted.map(point => {
      const label = point.label + ' · ' + formatPrice(point.value, unit)
      const style = { left: pct(point.value) + '%' }
      return <li key={point.id}>
        <span>{point.id}</span>
        <div className="price-plot">
          <span className="price-band" style={{ left: pct(low) + '%', width: (pct(high) - pct(low)) + '%' }} aria-hidden="true" />
          <span className="price-median" style={{ left: pct(median) + '%' }} aria-hidden="true" />
          {'href' in point ? <a style={style} href={point.href} aria-label={label} title={label} />
            : <button type="button" style={style} onClick={point.select} aria-label={label} title={label} />}
        </div>
        <span>{formatCompactVnd(point.value, unit)}</span>
      </li>
    })}</ol>
  </figure>
}
