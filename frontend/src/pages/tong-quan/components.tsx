import { useCallback } from 'react'
import type { ReactNode } from 'react'
import { api } from '@/api'
import { useRecords, Loading } from '../shared/records'
import { formatCompactVnd, formatDate } from '@/procurementFormat'

export const money = (value: number) => formatCompactVnd(value)
export const day = (value: string) => formatDate(value)
export type Tender = {
  code: string
  version: string
  title: string
  province: string
  closes: string
  budget: number
  reason?: string
}
export function useRound<T>(path: string) {
  const load = useCallback((key: string, signal: AbortSignal) => api<T>('r2/' + key, { signal }), [])
  return useRecords<T>(path, load)
}
export const Pending = Loading
export function Section({
  title,
  aside,
  children,
}: {
  title: string
  aside?: ReactNode
  children: ReactNode
}) {
  return (
    <section className="panel r2-section">
      <div className="r2-section-top">
        <h2>{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  )
}
export function NoticeLink({ row }: { row: Tender }) {
  return <a href={'/api/r2/tenders/' + row.code + '/' + row.version + '/download'}>{row.title}</a>
}
export function Bars({ rows }: { rows: { label: string; value: number; href: string }[] }) {
  const maximum = Math.max(1, ...rows.map((r) => r.value))
  return rows.length ? (
    <div className="r2-bars">
      {rows.map((r) => (
        <a key={r.label} href={r.href}>
          <span>{r.label}</span>
          <i>
            <b style={{ width: (100 * r.value) / maximum + '%' }} />
          </i>
          <strong>{r.value}</strong>
        </a>
      ))}
    </div>
  ) : (
    <p>Chưa có gói trong kỳ.</p>
  )
}
