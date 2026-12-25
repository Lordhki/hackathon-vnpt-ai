import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '@/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { noticeUrl } from '@/routes'
import { formatTime, formatPrice } from '@/procurementFormat'

export type Notice = {
  code: string; version: string; name: string; sector: string; province: string | null
  published_on: string; collected_at: string; closes_at: string | null
  procuring_entity: string | null; investor_name: string | null; has_award: number | null
  is_online: number | null; price: string | number | null; price_unit: string | null
}
export type NoticeDetail = Notice & {
  plan_no: string | null; opened_at: string | null; award_published_at: string | null
  award_decided_on: string | null; award_price: string | number | null; award_price_unit: string | null
  award_canceled_at: string | null; is_multi_lot: number | null; investor_code: string | null
  procuring_entity_code: string | null; award_winner_codes: string[]; award_winners: string[]
  saved_versions: { version: string }[]
}

const pageSize = 100
export async function notices(filters: Record<string, string>, signal?: AbortSignal) {
  const params = new URLSearchParams({ ...filters, saved_only: 'true', limit: String(pageSize) })
  const fetchPage = (offset: number) => {
    params.set('offset', String(offset))
    return api<{ items: Notice[]; total: number; as_of: string | null }>('procurement/notices?' + params, { signal })
  }
  const first = await fetchPage(0)
  const items = new Map(first.items.map(item => [item.code, item]))
  for (let offset = pageSize; offset < Math.min(first.total, 1000); offset += pageSize) {
    const next = await fetchPage(offset)
    if (next.total !== first.total || next.as_of !== first.as_of) throw new Error('Tập bản lưu đã đổi trong lúc tải. Hãy thử lại.')
    next.items.forEach(item => items.set(item.code, item))
  }
  if (items.size !== Math.min(first.total, 1000)) throw new Error('Không đối soát được tổng số mã với bảng. Hãy thử lại.')
  return { items: [...items.values()], total: first.total, asOf: first.as_of }
}

export async function details(items: Notice[], signal?: AbortSignal) {
  const rows: NoticeDetail[] = []
  let failed = 0
  // Giới hạn số yêu cầu đồng thời khi đọc từng bản chi tiết.
  for (let start = 0; start < Math.min(items.length, 100); start += 6) {
    signal?.throwIfAborted()
    const batch = await Promise.allSettled(items.slice(start, Math.min(start + 6, 100)).map(item =>
      api<NoticeDetail>('procurement/notices/' + [item.code, item.version].map(encodeURIComponent).join('/') + '?saved_only=true', { signal })))
    batch.forEach(result => result.status === 'fulfilled' ? rows.push(result.value) : failed++)
  }
  return { rows, failed, limited: items.length > 100 }
}

export function useRecords<T>(key: string | null, load: (key: string, signal: AbortSignal) => Promise<T>) {
  const [state, setState] = useState<{ key: string; data?: T; error?: string }>()
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    if (key === null) return
    const controller = new AbortController()
    load(key, controller.signal).then(
      data => { if (!controller.signal.aborted) setState({ key, data }) },
      error => { if (!controller.signal.aborted) setState({ key, error: error.message }) },
    )
    return () => controller.abort()
  }, [key, load, attempt])
  return { ...(state?.key === key ? state : undefined), retry: () => { setState(undefined); setAttempt(n => n + 1) } }
}

export const loadSnapshot = (key: string, signal: AbortSignal) => notices(Object.fromEntries(new URLSearchParams(key)), signal)
export async function loadDetailed(key: string, signal: AbortSignal) {
  const snapshot = await loadSnapshot(key, signal)
  return { ...snapshot, ...await details(snapshot.items, signal) }
}

export function Loading({ error, retry }: { error?: string; retry: () => void }) {
  return error ? <div className="failure" role="alert">{error} <Button onClick={retry} variant="outline">Thử lại</Button></div>
    : <p className="empty" role="status">Đang tải dữ liệu…</p>
}

export function Scope({ total, seen, asOf }: { total: number; seen: number; asOf: string | null }) {
  return <p className="records-scope">{seen}/{total} mã thông báo có bản lưu{asOf && ' · Bản thu thập gần nhất ' + formatTime(asOf.replace(' ', 'T') + (asOf.includes(' ') ? 'Z' : ''))}.</p>
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="filter-field">{label}{children}</label>
}

export function Select({ label, value, options, onChange }: {
  label: string; value: string; options: readonly (readonly [string, string])[]; onChange: (value: string) => void
}) {
  return <Field label={label}><select value={value} onChange={event => onChange(event.target.value)}>
    {options.map(([id, text]) => <option key={id} value={id}>{text}</option>)}
  </select></Field>
}

export function SearchFilters({ initial, onSearch }: { initial: string; onSearch: (query: string) => void }) {
  const params = new URLSearchParams(initial)
  return <form className="filters records-filters" onSubmit={event => {
    event.preventDefault()
    const next = new URLSearchParams(initial)
    for (const [key, value] of new FormData(event.currentTarget)) {
      const text = String(value).trim()
      if (text) next.set(key, text)
      else next.delete(key)
    }
    onSearch(next.toString())
  }}>
    <Field label="Tên hoặc mã thông báo"><Input name="q" maxLength={200} defaultValue={params.get('q') ?? ''} /></Field>
    <Field label="Lĩnh vực"><Input name="sector" maxLength={60} defaultValue={params.get('sector') ?? ''} /></Field>
    <Field label="Địa bàn"><Input name="province" maxLength={120} defaultValue={params.get('province') ?? ''} /></Field>
    <Field label="Ngày đăng từ"><Input type="date" name="published_from" defaultValue={params.get('published_from') ?? ''} /></Field>
    <Field label="Ngày đăng đến"><Input type="date" name="published_to" defaultValue={params.get('published_to') ?? ''} /></Field>
    <Field label="Phương thức"><select name="mode" defaultValue={params.get('mode') ?? ''}><option value="">Tất cả</option><option value="online">Qua mạng</option><option value="offline">Không qua mạng</option></select></Field>
    <Button type="submit">Áp dụng</Button>
  </form>
}

export function RecordTable<T>({ title, items, columns, rowKey, empty = 'Không có dòng phù hợp.' }: {
  title: string; items: T[]; columns: readonly { label: string; render: (row: T) => ReactNode }[]
  rowKey: (row: T) => string; empty?: string
}) {
  const [index, setIndex] = useState(0)
  const size = 12
  const page = Math.min(index, Math.max(0, Math.ceil(items.length / size) - 1))
  if (!items.length) return <p className="empty">{empty}</p>
  return <>
    <div className="table-wrap opportunity-table records-table" tabIndex={0} aria-label={title}>
      <table><caption className="sr-only">{title}</caption>
        <thead><tr>{columns.map(col => <th key={col.label} scope="col">{col.label}</th>)}</tr></thead>
        <tbody>{items.slice(page * size, (page + 1) * size).map(row => <tr key={rowKey(row)}>
          {columns.map((col, i) => i === 0 ? <th key={col.label} scope="row">{col.render(row)}</th>
            : <td key={col.label}><span className="mobile-data-label" aria-hidden="true">{col.label}</span>{col.render(row)}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
    {items.length > size && <div className="actions records-pagination">
      <Button variant="outline" disabled={!page} onClick={() => setIndex(page - 1)}>Trang trước</Button>
      <span role="status">Trang {page + 1}/{Math.ceil(items.length / size)}</span>
      <Button variant="outline" disabled={(page + 1) * size >= items.length} onClick={() => setIndex(page + 1)}>Trang sau</Button>
    </div>}
  </>
}

export function NoticeLink({ row, sources = false }: { row: Notice; sources?: boolean }) {
  return <><a className="row-link" href={noticeUrl(row.code, row.version) + (sources ? '#tai-lieu' : '')}>{row.name}</a>
    <small>{row.code} · Bản {row.version}</small></>
}
export const noticeColumns = [
  { label: 'Thông báo', render: (row: Notice) => <NoticeLink row={row} /> },
  { label: 'Ngày đăng', render: (row: Notice) => row.published_on ? formatTime(row.published_on) : 'Chưa lưu' },
  { label: 'Giá gói', render: (row: Notice) => formatPrice(row.price, row.price_unit) },
]

export function Bars({ values, selected, onSelect, label, vertical = false, format = String }: {
  values: [string, number][]; selected: string; onSelect: (value: string) => void; label: string
  vertical?: boolean; format?: (value: number) => string
}) {
  const max = Math.max(1, ...values.map(([, value]) => value))
  return <div className={vertical ? 'records-bars records-columns' : 'records-bars'} role="group" aria-label={label}>
    {values.map(([key, value]) => <button type="button" key={key} aria-pressed={selected === key} onClick={() => onSelect(selected === key ? '' : key)}>
      <span>{key}</span><span className="procurement-track" aria-hidden="true">
        <span style={vertical ? { height: 100 * value / max + '%' } : { width: 100 * value / max + '%' }} />
      </span><strong>{format(value)}</strong>
    </button>)}
    <div className="records-axis" aria-hidden="true"><span>{format(0)}</span><span>{format(max)}</span></div>
  </div>
}

export function tally<T>(items: T[], label: (row: T) => string): [string, number][] {
  const counts = new Map<string, number>()
  items.forEach(item => {
    const key = label(item)
    if (key) counts.set(key, (counts.get(key) ?? 0) + 1)
  })
  return [...counts]
}

export function exportCsv(filename: string, rows: (string | number | null)[][]) {
  const encodeCell = (value: string | number | null) => {
    const text = String(value ?? '')
    const safe = typeof value === 'string' && /^\s*[=+\-@\t\r]/.test(text) ? "'" + text : text
    return '"' + safe.replaceAll('"', '""') + '"'
  }
  const url = URL.createObjectURL(new Blob(['\uFEFF', rows.map(row => row.map(encodeCell).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function quantile(values: number[], percentile: number) {
  const ordered = [...values].sort((a, b) => a - b)
  const index = (ordered.length - 1) * percentile
  const lower = Math.floor(index)
  return ordered[lower] + (ordered[Math.ceil(index)] - ordered[lower]) * (index - lower)
}
