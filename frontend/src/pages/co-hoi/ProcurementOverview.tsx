import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { count } from '@/procurementFormat'

export type SectorCount = { sector: string; count: number }

export type ProcurementSummary = {
  total: number
  online: number
  with_text: number
  with_files: number
  files_only: number
  first_date: string | null
  last_date: string | null
  by_sector: SectorCount[]
}

const percent = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 1 })
export const documentGroups = { text: 'Có trích đoạn E-HSMT', files: 'Chỉ có tệp lưu' } as const
export type DocumentGroup = keyof typeof documentGroups
export const documentKeys = ['text', 'files'] as const
export type DocumentFacets = Record<DocumentGroup, number>

const sectorPageSize = 5
const searchText = (text: string) => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replaceAll('đ', 'd')

export function SectorRanking({ sectors, active, select }: { sectors: SectorCount[]; active: string; select: (sector: string) => void }) {
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const total = sectors.reduce((sum, item) => sum + item.count, 0)
  const highest = sectors.reduce((max, item) => Math.max(max, item.count), 0)
  const step = Math.max(1, Math.ceil(highest / 4))
  const ceiling = step * 4
  const needle = searchText(query.trim())
  const matches = sectors.filter(item => searchText(item.sector).includes(needle))
  const pages = Math.max(1, Math.ceil(matches.length / sectorPageSize))
  const currentPage = Math.min(page, pages - 1)
  const start = currentPage * sectorPageSize
  return <figure className="panel sector-chart">
    <figcaption className="panel-heading"><h2>Thông báo theo lĩnh vực</h2>
      <p>{count(total)} mã trước khi lọc lĩnh vực. Chọn một dòng để lọc.</p>
    </figcaption>
    {sectors.length > sectorPageSize && <Input className="sector-rank-search" type="search" aria-label="Tìm lĩnh vực"
      placeholder="Tìm lĩnh vực" value={query} onChange={event => {
        setQuery(event.target.value)
        setPage(0)
      }} />}
    {matches.length === 0 ? <p className="empty" role="status">Không tìm thấy lĩnh vực phù hợp.</p> : <>
      <ul className="sector-ranking">
        {matches.slice(start, start + sectorPageSize).map(({ sector, count: value }) =>
          <li key={sector}><button type="button" className="sector-rank-row"
            title={`${sector} · ${count(value)} thông báo (${percent.format(value / total)})`}
            aria-label={`${sector}, ${count(value)} thông báo`} aria-pressed={active === sector}
            onClick={() => select(active === sector ? '' : sector)}>
            <span className="sector-rank-label">{sector}{active === sector && <small>Đang lọc</small>}</span>
            <span className="sector-rank-plot" aria-hidden="true">
              <span className="sector-rank-line" style={{ width: `${value / ceiling * 100}%` }} />
            </span>
            <strong>{count(value)}</strong>
          </button></li>
        )}
      </ul>
      <div className="sector-rank-axis" aria-hidden="true">
        <span />
        <div>{[0, step, step * 2, step * 3, ceiling].map((tick, index) => <span key={tick} style={{ left: `${index * 25}%` }}>{count(tick)}</span>)}</div>
        <span />
      </div>
      {pages > 1 && <nav className="sector-rank-pagination" aria-label="Trang lĩnh vực">
        <span aria-live="polite">{count(start + 1)}–{count(Math.min(start + sectorPageSize, matches.length))} / {count(matches.length)} lĩnh vực</span>
        <Button variant="outline" size="icon" aria-label="Nhóm lĩnh vực trước" disabled={!currentPage}
          onClick={() => setPage(currentPage - 1)}><ChevronLeft aria-hidden="true" /></Button>
        <Button variant="outline" size="icon" aria-label="Nhóm lĩnh vực sau" disabled={currentPage >= pages - 1}
          onClick={() => setPage(currentPage + 1)}><ChevronRight aria-hidden="true" /></Button>
      </nav>}
    </>}
  </figure>
}

export function DocumentCoverage({ facets, active, select }: {
  facets: DocumentFacets; active: DocumentGroup | ''; select: (group: DocumentGroup | '') => void
}) {
  const total = facets.text + facets.files
  const groups = documentKeys.map(key => ({
    key, label: documentGroups[key], count: facets[key], share: total ? facets[key] / total : 0,
  }))

  return <figure className="panel coverage-chart">
    <figcaption className="panel-heading"><h2>Tài liệu đã lưu</h2>
      <p>{count(total)} mã trước khi lọc tài liệu. Chọn một dòng để lọc.</p>
    </figcaption>
    {total > 0 ? <>
      <div className="coverage-stack" aria-hidden="true">{groups.map(group =>
        <span key={group.key} data-group={group.key} style={{ width: group.share * 100 + '%' }} />)}</div>
      <ul className="procurement-coverage">{groups.map(({ key, label, count: value, share }) =>
        <li key={key}>
          <button type="button" data-group={key} aria-pressed={active === key}
            disabled={value === 0 && active !== key} onClick={() => select(active === key ? '' : key)}>
            <span className="coverage-key" aria-hidden="true" />
            <span>{label}{active === key && <small>Đang lọc</small>}</span>
            <strong>{count(value)} <span>({percent.format(share)})</span></strong>
          </button>
        </li>)}</ul>
    </> : <p className="empty">Chưa có mã phù hợp để tính tỷ lệ.</p>}
  </figure>
}
