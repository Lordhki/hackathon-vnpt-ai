import { useEffect } from 'react'
import { NoticeLink, Pending, Section, useRound, money } from './components'
import type { Tender } from './components'

export function sourceUrl(days: number, view: string, extra: Record<string, string> = {}) {
  return '/tong-quan?' + new URLSearchParams({ days: String(days), view, ...extra }) + '#nguon'
}
type Product = { model: string; name: string; unit: string }
type Asset = { id: string; round: number; name: string; province: string }
function Products() {
  const state = useRound<{ models: Product[] }>('analysis/options')
  return state.data ? (
    <ul>
      {state.data.models.map((r) => (
        <li key={r.model}>
          {r.model} · {r.name} ({r.unit})
        </li>
      ))}
    </ul>
  ) : (
    <Pending {...state} />
  )
}
function Assets() {
  const state = useRound<{ items: Asset[] }>('special/auctions')
  if (!state.data) return <Pending {...state} />
  const latest = new Map<string, Asset>()
  for (const r of state.data.items) if ((latest.get(r.id)?.round ?? 0) < r.round) latest.set(r.id, r)
  return (
    <ul>
      {Array.from(latest.values(), (r) => (
        <li key={r.id}>
          <a href={'/api/r2/special/auction/' + r.id + '/' + r.round + '/rules'}>
            {r.id} · {r.name}
          </a>{' '}
          · {r.province}
        </li>
      ))}
    </ul>
  )
}
function TenderRows({ items, total }: { items: Tender[]; total: number }) {
  return (
    <>
      <p>{total} hồ sơ · Chọn tên để tải HSMT đúng phiên bản.</p>
      {items.map((r) => (
        <div className="r2-line" key={r.code}>
          <div>
            <small>
              {r.code}/{r.version} · {r.province}
            </small>
            <NoticeLink row={r} />
            {r.reason && <p>{r.reason}</p>}
          </div>
          <strong>{money(r.budget)}</strong>
        </div>
      ))}
    </>
  )
}
export function OverviewSource({
  view,
  days,
  start,
  end,
  params,
}: {
  view: string
  days: number
  start: string
  end: string
  params: URLSearchParams
}) {
  const titles: Record<string, string> = {
    new: 'Hồ sơ đăng trong kỳ',
    medical: 'Hồ sơ Y tế trong kỳ',
    matches: 'Gói phù hợp với đội',
    due: 'Hồ sơ sắp đóng thầu',
    sector: 'Hồ sơ theo lĩnh vực',
    month: 'Hồ sơ theo tháng',
    models: 'Model và mặt hàng',
    assets: 'Tài sản và quy chế phiên gần nhất',
  }
  useEffect(() => {
    if (location.hash === '#nguon') document.getElementById('nguon')?.focus()
  }, [view])
  if (!Object.hasOwn(titles, view)) return null
  const offset = Math.max(0, Number.parseInt(params.get('offset') || '0') || 0)
  const filters: Record<string, string> = { scope: 'demo', limit: '100', offset: String(offset) }
  if (['new', 'medical', 'sector'].includes(view)) filters.published_from = start
  if (view === 'medical') filters.sector = 'Y tế'
  if (view === 'sector') filters.sector = params.get('sector') || ''
  if (view === 'month') filters.month = params.get('month') || ''
  if (view === 'due') {
    filters.status = 'Đang mở'
    filters.closes_to = end
  }
  return (
    <div id="nguon" tabIndex={-1}>
      <Section
        title={
          titles[view] +
          (filters.sector && view === 'sector'
            ? ' · ' + filters.sector
            : filters.month
              ? ' · ' + filters.month
              : '')
        }
        aside={<a href={'/tong-quan?days=' + days}>Đóng danh sách</a>}
      >
        <div className="overview-source">
          {view === 'models' ? (
            <Products />
          ) : view === 'assets' ? (
            <Assets />
          ) : (
            <CatalogSource
              path={
                view === 'matches'
                  ? 'matches?qualified_only=true'
                  : 'catalog?' + new URLSearchParams(filters)
              }
              params={params}
              offset={offset}
            />
          )}
        </div>
      </Section>
    </div>
  )
}
function CatalogSource({
  path,
  params,
  offset,
}: {
  path: string
  params: URLSearchParams
  offset: number
}) {
  const state = useRound<{ items: Tender[]; total?: number }>(path)
  if (!state.data) return <Pending {...state} />
  const { items } = state.data
  const total = state.data.total ?? items.length
  function page(n: number) {
    const next = new URLSearchParams(params)
    next.set('offset', String(n))
    return '/tong-quan?' + next + '#nguon'
  }
  return (
    <>
      <TenderRows items={items} total={total} />
      <div className="r2-line">
        {offset > 0 && <a href={page(Math.max(0, offset - 100))}>← Trang trước</a>}
        {offset + items.length < total && <a href={page(offset + 100)}>Trang sau →</a>}
      </div>
    </>
  )
}
