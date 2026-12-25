import { ArrowLeft, ArrowUpRight, Download, FileText, Search } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { MouseEvent, ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from '@/api'
import { documentKeys, DocumentCoverage, SectorRanking } from './ProcurementOverview'
import type { DocumentFacets, DocumentGroup, ProcurementSummary, SectorCount } from './ProcurementOverview'
import { NoticeAward, NoticeFactsPanel, NoticeTimeline } from './ProcurementNoticeInfo'
import type { NoticeInsights } from './ProcurementNoticeInfo'
import { count, formatCompactVnd, formatDate, formatPrice, formatTime } from '@/procurementFormat'
import { caseUrl, noticeUrl, routeParts } from '@/routes'

const savedQuery = '?saved_only=true'
const bidSelection = { method: 'POST', headers: { 'Content-Type': 'application/json' } }

type Notice = {
  code: string
  version: string
  fit_reasons?: string[]
  name: string
  sector: string
  published_on: string
  collected_at: string
  closes_at: string | null
  province: string | null
  procuring_entity: string | null
  investor_name: string | null
  price: number | string | null
  price_unit: string | null
  is_online: number | null
  has_award: number | null
  files_saved: number
  sections_saved: number
}
type Material = {
  item_key: string
  label: string
  source_url: string | null
  downloaded: number
  text_saved: number
  is_award_decision: boolean
}
type NoticeDetail = Notice & Partial<NoticeInsights> & {
  saved_versions: { version: string; collected_at: string }[]
  materials: Material[]
  official_url: string | null
  bid_form: string | null
  award_published_at: string | null
}
type Listing = { items: Notice[]; total: number; summary?: ProcurementSummary; as_of?: string | null; has_fit_profile?: boolean; sector_facets?: SectorCount[]; document_facets?: DocumentFacets }
const advancedLabels = {
  price_min: 'Giá từ (VND)', price_max: 'Giá đến (VND)',
  province: 'Tỉnh hoặc thành phố', published_from: 'Ngày đăng từ', published_to: 'Ngày đăng đến',
  closing_from: 'Hạn đóng từ', closing_to: 'Hạn đóng đến', plan: 'Mã kế hoạch',
  investor: 'Mã chủ đầu tư', buyer: 'Mã bên mời thầu', contractor: 'Mã nhà thầu trúng',
}
const advancedKeys = Object.keys(advancedLabels) as (keyof typeof advancedLabels)[]
type Filters = { open: boolean; query: string; sector: string; mode: string; sort: string; documents: DocumentGroup | ''; advanced: URLSearchParams }

const limit = 10
const detailPath = (code: string, version: string) =>
  'procurement/notices/' + [code, version].map(encodeURIComponent).join('/')
const locationParams = () => new URLSearchParams(location.search)
const url = (params: URLSearchParams, path = '/co-hoi') => path + (params.size ? '?' + params : '')
const officialSearch = 'https://muasamcong.mof.gov.vn/web/guest/contractor-selection'
function priceLabel({ price, price_unit }: Notice) {
  return formatPrice(price, price_unit)
}

function documentLabel(notice: Notice) {
  if (notice.sections_saved > 0) return 'Có trích đoạn E-HSMT'
  if (notice.files_saved > 0) return 'Có tệp lưu'
  return 'Chưa có bản lưu'
}

function useProcurement<T>(path: string | null) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>()
  useEffect(() => {
    if (!path) return
    const request = new AbortController()
    api<T>(path, { signal: request.signal })
      .then(data => { if (!request.signal.aborted) setResult({ path, data }) })
      .catch(error => { if (!request.signal.aborted) setResult({ path, error: error instanceof Error ? error.message : 'Không thể tải dữ liệu.' }) })
    return () => request.abort()
  }, [path, revision])
  return {
    ...(result?.path === path ? result : {}),
    retry: () => { setResult(undefined); setRevision(value => value + 1) },
  }
}

function LoadState({ error, retry }: { error?: string; retry: () => void }) {
  return error
    ? <div className="panel failure" role="alert">{error}<Button variant="outline" onClick={retry}>Thử lại</Button></div>
    : <p className="empty" role="status">Đang tải dữ liệu…</p>
}

function SourceLink({ href, children }: { href: string; children: ReactNode }) {
  return <a className="row-link procurement-link" href={href} target="_blank" rel="noreferrer">{children} <ArrowUpRight size={15} aria-hidden="true" /></a>
}

function NoticeDocuments({ notice, path, children }: { notice: NoticeDetail; path: string; children?: ReactNode }) {
  const [selected, setSelected] = useState<Material>()
  const [search, setSearch] = useState('')
  const needle = search.trim().toLocaleLowerCase('vi')
  const materials = notice.materials.filter(item => item.label.toLocaleLowerCase('vi').includes(needle))
  const materialPath = selected ? path + '/materials/' + encodeURIComponent(selected.item_key) : null
  const reading = useProcurement<{ text: string; page?: number }>(materialPath && materialPath + '/content' + savedQuery)
  const sections = materials.filter(item => item.text_saved)
  const files = materials
    .filter(item => item.downloaded)
    .sort((a, b) => Number(b.is_award_decision) - Number(a.is_award_decision) || b.downloaded - a.downloaded)
  return <section className="panel procurement-documents" id="tai-lieu" tabIndex={-1} aria-labelledby="notice-documents">
    <div className="panel-heading">
      <h2 id="notice-documents">Hồ sơ và tài liệu</h2>
      <p>{count(notice.sections_saved)} trang có trích đoạn E-HSMT · {count(notice.files_saved)} tệp đã lưu</p>
    </div>
    {notice.materials.length > 1 && <label className="filter-field">Tìm trong mục lục và tên tệp
      <Input type="search" value={search} onChange={event => setSearch(event.target.value)} />
    </label>}
    {needle && !materials.length && <p role="status">Không tìm thấy mục hoặc tệp phù hợp.</p>}
    {sections.length > 0 && <section aria-labelledby="notice-content">
      <h3 id="notice-content">Trích đoạn E-HSMT <span className="procurement-section-count">{count(notice.sections_saved)} trang có văn bản</span></h3>
      <ul>{sections.map(item => <li key={item.item_key}>
        {item.text_saved
          ? <button className="row-link" aria-expanded={selected?.item_key === item.item_key} onClick={() => setSelected(selected?.item_key === item.item_key ? undefined : item)}>{item.label}{Number(item.item_key.split(':').at(-1)) > 1 && ' · Trang ' + item.item_key.split(':').at(-1)}</button>
          : <>{item.label}<small>Chưa có văn bản đã lưu</small></>}
        {selected?.item_key === item.item_key && (reading.data
          ? <div className="procurement-excerpt"><small>Bản trích từ nguồn{reading.data.page != null && ` · Trang nội dung ${reading.data.page}`}</small><p>{reading.data.text}</p></div>
          : <LoadState {...reading} />)}
      </li>)}</ul>
    </section>}
    <section aria-labelledby="notice-files">
      <h3 id="notice-files">Tệp đính kèm <span className="procurement-section-count">{count(files.length)} tệp đã lưu</span></h3>
      {files.length ? <ul>{files.map(item => <li className="procurement-file" key={item.item_key}>
        <div className="procurement-file-name">
          <FileText size={20} aria-hidden="true" />
          <div>
            {item.is_award_decision && <small>Quyết định phê duyệt kết quả lựa chọn nhà thầu</small>}
            <strong>{item.label}</strong>
            {!item.downloaded && <small>Chưa có bản lưu</small>}
          </div>
        </div>
        <div className="actions">
          {item.downloaded && <Button asChild variant="outline"><a href={'/api/' + path + '/materials/' + encodeURIComponent(item.item_key) + '/file' + savedQuery} target="_blank" rel="noreferrer"><Download size={16} /> Mở bản lưu<span className="sr-only"> · {item.label}</span></a></Button>}
          {item.source_url && <SourceLink href={item.source_url}>Mở tệp nguồn<span className="sr-only"> · {item.label}</span></SourceLink>}
        </div>
      </li>)}</ul> : <p className="empty">{needle ? 'Không có tệp khớp từ khóa.' : 'Chưa ghi nhận tệp đính kèm trong bản thu thập.'}</p>}
    </section>
    {children}
  </section>
}

function RelatedPlan({ plan, code, version }: { plan: string; code: string; version: string }) {
  const [open, setOpen] = useState(false)
  const params = new URLSearchParams({ plan, limit: '5', saved_only: 'true' })
  const related = useProcurement<Listing>(open ? 'procurement/notices?' + params : null)
  return <details className="related-plan" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary className="row-link">Thông báo cùng kế hoạch {plan}</summary>
    {open && (related.data ? <>
      <p>{count(related.data.total)} mã thông báo có bản lưu trong kế hoạch này.</p>
      {related.data.items.length > 0 && <ul className="related-plan-list">{related.data.items.map(item => {
        const next = new URLSearchParams({ plan })
        return <li key={item.code + '/' + item.version}>
          {item.code === code && item.version === version
            ? <strong>{item.name} · {item.code} ({item.version}) · Đang xem</strong>
            : <a className="row-link" href={url(next, noticeUrl(item.code, item.version))}>{item.name} · {item.code} ({item.version})</a>}
        </li>
      })}</ul>}
      {related.data.total > 0
        ? <a className="row-link" href={url(new URLSearchParams({ plan }))}>Xem toàn bộ thông báo cùng kế hoạch</a>
        : <p className="empty">Chưa có thông báo nào nối với mã kế hoạch này trong danh mục có bản lưu.</p>}
    </> : <LoadState {...related} />)}
  </details>
}

function NoticeSpace({ code, version, back }: { code: string; version: string; back: () => void }) {
  const path = detailPath(code, version)
  const detail = useProcurement<NoticeDetail>(path + savedQuery)
  const notice = detail.data
  const heading = useRef<HTMLHeadingElement>(null)
  const [adding, setAdding] = useState(false)
  const [error, setError] = useState('')
  async function addToQueue() {
    setAdding(true)
    setError('')
    try {
      await api('bid-workspace/cases', { ...bidSelection, body: JSON.stringify({ code, version }) })
      location.assign(caseUrl(code, version))
    } catch (failure) { setError((failure as Error).message) }
    finally { setAdding(false) }
  }
  useEffect(() => {
    if (!notice) return
    const target = location.hash === '#tai-lieu' ? document.getElementById('tai-lieu') : heading.current
    target?.focus({ preventScroll: true })
    if (location.hash === '#tai-lieu') target?.scrollIntoView()
  }, [notice])
  function showDocuments() {
    const documents = document.getElementById('tai-lieu')
    documents?.focus({ preventScroll: true })
    documents?.scrollIntoView()
  }
  return <div className="page-density notice-detail-page">
    <Button variant="ghost" onClick={back}><ArrowLeft size={17} /> Về danh sách</Button>
    {!notice ? <LoadState {...detail} /> : <>
      <section className="procurement-hero notice-hero">
        <div><span className="notice-reference">{notice.code} · {notice.sector} · {notice.version === 'unknown' ? 'Phiên bản chưa xác minh' : `Phiên bản ${notice.version}`}</span>
          <h2 ref={heading} tabIndex={-1}>{notice.name}</h2>
          <dl className="notice-key-figures">
            <div><dt>Giá gói thầu</dt><dd title={priceLabel(notice)}>{formatCompactVnd(notice.price, notice.price_unit)}</dd></div>
            <div><dt>Hạn đóng (giờ VN)</dt><dd>{notice.closes_at ? formatTime(notice.closes_at) : 'Chưa có dữ liệu'}</dd></div>
          </dl>
          <p>{[notice.procuring_entity, notice.province].filter(Boolean).join(' · ') || 'Chưa có tên bên mời thầu và địa bàn trong bản thu thập.'}</p>
        </div>
        <div className="actions notice-hero-actions">
          {notice.materials.length > 0 && <button className="procurement-jump notice-documents-action" onClick={showDocuments}>Xem tài liệu <FileText size={16} aria-hidden="true" /></button>}
          <Button disabled={adding} onClick={() => void addToQueue()}>{adding ? 'Đang lưu…' : 'Đưa vào rà soát'}</Button>
          <SourceLink href={notice.official_url ?? officialSearch}>{notice.official_url ? 'Xem trên Mua Sắm Công' : 'Tra cứu trên Mua Sắm Công'}</SourceLink>
        </div>
      </section>
      {error && <p role="alert" className="failure">{error}</p>}
      <div className="notice-dashboard">
        <div className="notice-column">
          <NoticeFactsPanel notice={notice} price={priceLabel(notice)}>
            {notice.plan_no && <RelatedPlan plan={notice.plan_no} code={code} version={version} />}
          </NoticeFactsPanel>
          <NoticeTimeline notice={notice} officialUrl={notice.official_url} versions={notice.saved_versions} code={notice.code} />
          <div className="records-actions">
            {notice.plan_no && <a className="row-link" href={'/ho-so-lien-quan?' + new URLSearchParams({ plan: notice.plan_no })}>Mở hồ sơ cùng kế hoạch</a>}
            {notice.has_award === 1 && <a className="row-link" href={'/phan-tich/gia-tham-chieu?' + new URLSearchParams({ code: notice.code, sector: notice.sector })}>Đối chiếu giá tham chiếu</a>}
          </div>
        </div>
        <div className="notice-column">
          <NoticeDocuments notice={notice} path={path}>
            {notice.saved_versions.length > 1 && <details>
              <summary className="row-link">Lịch sử phiên bản ({notice.saved_versions.length})</summary>
              <ul className="related-plan-list">{notice.saved_versions.map(item =>
                <li key={item.version}>{item.version === version ? <strong>Phiên bản {item.version} · đang xem</strong>
                  : <a className="row-link" href={url(locationParams(), noticeUrl(code, item.version))}
                    onClick={event => {
                      if (event.button || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return
                      event.preventDefault()
                      history.replaceState(history.state, '', event.currentTarget.href)
                      dispatchEvent(new PopStateEvent('popstate'))
                      window.scrollTo(0, 0)
                    }}>Mở phiên bản {item.version}</a>}
                  <small>Bản thu thập {formatTime(item.collected_at.replace(' ', 'T') + 'Z')}</small></li>)}</ul>
            </details>}
          </NoticeDocuments>
          <NoticeAward notice={notice} path={path} showDocuments={showDocuments} hasDecision={notice.materials.some(material => material.is_award_decision)} />
        </div>
      </div>
      <p className="notice-collected">Bản dữ liệu lưu lúc {formatTime(`${notice.collected_at.replace(' ', 'T')}Z`)} (giờ Việt Nam)</p>
    </>}
  </div>
}

export function ProcurementCatalog() {
  const [overviewOpen, setOverviewOpen] = useState(false)
  const [params, setParams] = useState(locationParams)
  const [, code, version] = routeParts()
  const offset = Math.min(100000, Math.max(0, parseInt(params.get('offset') ?? '0', 10) || 0))
  const mode = params.get('mode')
  const sortValue = params.get('sort')
  const sort = sortValue === 'closing' || sortValue === 'fit' ? sortValue : ''
  const documents = documentKeys.find(key => key === params.get('documents')) ?? ''
  const advanced = new URLSearchParams(advancedKeys.flatMap(key => {
    const value = params.get(key)
    return value ? [[key, value]] : []
  }))
  const filters: Filters = { open: params.get('open') === 'true', query: params.get('q') ?? '', sector: params.get('linh-vuc') ?? '', mode: mode === 'online' || mode === 'offline' ? mode : '', sort, documents, advanced }
  const sectorSelect = useRef<HTMLSelectElement>(null)
  const advancedDetails = useRef<HTMLDetailsElement>(null)
  const documentsSelect = useRef<HTMLSelectElement>(null)
  const apiParams = new URLSearchParams(filters.advanced)
  apiParams.set('q', filters.query)
  apiParams.set('saved_only', 'true')
  if (filters.open) apiParams.set('open_only', 'true')
  apiParams.set('limit', String(limit))
  apiParams.set('offset', String(offset))
  if (filters.sector) apiParams.set('sector', filters.sector)
  if (filters.mode) apiParams.set('mode', filters.mode)
  if (filters.sort) apiParams.set('sort', filters.sort)
  if (filters.documents) apiParams.set('documents', filters.documents)
  const listing = useProcurement<Listing>(code && version ? null : 'procurement/notices?' + apiParams)

  useEffect(() => {
    function onPopState() { setParams(locationParams()) }
    addEventListener('popstate', onPopState)
    return () => removeEventListener('popstate', onPopState)
  }, [])

  function applyFilters(nextFilters: Filters, nextOffset = 0) {
    const next = new URLSearchParams(nextFilters.advanced)
    if (nextFilters.open) next.set('open', 'true')
    if (nextFilters.query) next.set('q', nextFilters.query)
    if (nextFilters.sector) next.set('linh-vuc', nextFilters.sector)
    if (nextFilters.mode) next.set('mode', nextFilters.mode)
    if (nextFilters.sort) next.set('sort', nextFilters.sort)
    if (nextFilters.documents) next.set('documents', nextFilters.documents)
    if (nextOffset) next.set('offset', String(nextOffset))
    history.replaceState(null, '', url(next))
    setParams(next)
  }

  function openNotice(event: MouseEvent<HTMLAnchorElement>) {
    if (event.button || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return
    event.preventDefault()
    history.replaceState({ noticeListScroll: window.scrollY, noticeLink: event.currentTarget.getAttribute('href') }, '')
    history.pushState({ fromNoticeList: true }, '', event.currentTarget.href)
    dispatchEvent(new PopStateEvent('popstate'))
    window.scrollTo(0, 0)
  }

  useEffect(() => {
    if (!code && listing.data && history.state?.noticeListScroll != null) {
      const { noticeListScroll, noticeLink } = history.state
      const link = Array.from(document.querySelectorAll<HTMLAnchorElement>('.procurement-table a')).find(item => item.getAttribute('href') === noticeLink)
      link?.focus({ preventScroll: true })
      window.scrollTo(0, noticeListScroll)
      history.replaceState(null, '')
    }
  }, [code, listing.data])

  if (code && version) return <NoticeSpace key={code + '/' + version} code={code} version={version} back={() => {
    if (history.state?.fromNoticeList) history.back()
    else location.assign(url(params))
  }} />

  const isFiltered = Boolean(filters.open || filters.query || filters.sector || filters.mode || filters.documents || filters.advanced.size)
  const sectors = listing.data?.sector_facets ?? listing.data?.summary?.by_sector ?? []
  return <div className="page-density notice-list-page">

    <section className="panel procurement-filters" aria-label="Bộ lọc cơ hội">
      <div className="filters procurement-primary-filters">
        <label className="filter-field filter-search">Tìm theo tên hoặc mã thông báo
          <span className="search"><Search size={17} aria-hidden="true" /><Input type="search" maxLength={200} value={filters.query} onChange={event => applyFilters({ ...filters, query: event.target.value })} /></span>
        </label>
        <label className="filter-field">Hạn nộp
          <select value={filters.open ? 'open' : ''} onChange={event => applyFilters({ ...filters, open: event.target.value === 'open' })}>
            <option value="">Mọi thời hạn</option><option value="open">Còn hạn</option>
          </select>
        </label>
        <label className="filter-field">Tài liệu
          <select ref={documentsSelect} value={filters.documents} onChange={event => applyFilters({ ...filters, documents: documentKeys.find(key => key === event.target.value) ?? '' })}>
            <option value="">Mọi bản lưu</option>
            <option value="text">Có trích đoạn{listing.data?.document_facets && ` (${count(listing.data.document_facets.text)})`}</option>
            <option value="files">Chỉ có tệp{listing.data?.document_facets && ` (${count(listing.data.document_facets.files)})`}</option>
          </select>
        </label>
        {isFiltered && <Button variant="outline" onClick={() => {
          documentsSelect.current?.focus()
          applyFilters({ ...filters, open: false, query: '', sector: '', mode: '', documents: '', advanced: new URLSearchParams() })
        }}>Xóa bộ lọc</Button>}
      </div>
      <details className="procurement-advanced" ref={advancedDetails}>
        <summary className="row-link">Lọc thêm{filters.sector ? ` · ${filters.sector}` : ''}{advanced.size > 0 && ` (${advanced.size})`}</summary>
        <div className="filters procurement-secondary-filters">
          <label className="filter-field">Lĩnh vực
            <select ref={sectorSelect} value={filters.sector} onChange={event => applyFilters({ ...filters, sector: event.target.value })}>
              <option value="">Mọi lĩnh vực</option>{sectors.map(({ sector }) => <option key={sector}>{sector}</option>)}
              {filters.sector && !sectors.some(({ sector }) => sector === filters.sector) && <option>{filters.sector}</option>}
            </select>
          </label>

          <label className="filter-field">Tham dự
            <select disabled={Boolean(listing.data && !listing.data.summary)} value={filters.mode} onChange={event => applyFilters({ ...filters, mode: event.target.value })}>
              <option value="">Mọi phương thức</option><option value="online">Qua mạng</option><option value="offline">Không qua mạng</option>
            </select>
          </label>
          <label className="filter-field">Sắp xếp danh sách
            <select value={filters.sort} onChange={event => applyFilters({ ...filters, sort: event.target.value })}>
              <option value="">Ngày đăng mới nhất</option><option value="closing">Hạn đóng tăng dần</option><option value="fit" disabled={!listing.data?.has_fit_profile && sort !== 'fit'}>Phù hợp hồ sơ</option>
            </select>
          </label>
        </div>
        <form className="filters" key={advanced.toString()} onSubmit={event => {
          event.preventDefault()
          const values = new FormData(event.currentTarget)
          const next = new URLSearchParams()
          advancedKeys.forEach(key => {
            const value = String(values.get(key) ?? '').trim()
            if (value) next.set(key, value)
          })
          applyFilters({ ...filters, advanced: next })
        }}>
          {advancedKeys.map(key => <label key={key} className="filter-field">{advancedLabels[key]}
            <Input name={key} type={key.startsWith('price_') ? 'number' : key.startsWith('published_') || key.startsWith('closing_') ? 'date' : 'text'}
              min={key.startsWith('price_') ? 0 : undefined}
              maxLength={key === 'province' ? 120 : 64} defaultValue={advanced.get(key) ?? ''} />
          </label>)}
          <Button type="submit" variant="outline">Áp dụng</Button>
        </form>
      </details>
      {advanced.size > 0 && <p className="empty procurement-advanced-active">
        {advancedKeys.filter(key => advanced.has(key)).map(key => `${advancedLabels[key]} ${advanced.get(key)}`).join(' · ')}
      </p>}
    </section>
    {!listing.data ? <LoadState {...listing} /> : <>
      {(sectors.length > 0 || listing.data.document_facets) && <details className="panel catalog-overview" open={overviewOpen} onToggle={event => setOverviewOpen(event.currentTarget.open)}>
        <summary className="row-link">Tổng quan theo bộ lọc</summary>
        <section className="catalog-visuals" aria-label="Tổng quan theo bộ lọc">
          <SectorRanking sectors={sectors} active={filters.sector} select={sector => {
            applyFilters({ ...filters, sector })
            if (advancedDetails.current) advancedDetails.current.open = true
            sectorSelect.current?.focus({ preventScroll: true })
          }} />
          {listing.data.document_facets && <DocumentCoverage facets={listing.data.document_facets} active={filters.documents} select={documents => {
            applyFilters({ ...filters, documents })
            documentsSelect.current?.focus({ preventScroll: true })
          }} />}
        </section>
      </details>}
      <section className="panel procurement-catalog" id="danh-sach" tabIndex={-1} aria-labelledby="notice-list-title">
        <div className="panel-heading"><h2 id="notice-list-title">Danh sách thông báo</h2>
          <p className="result-count" role="status">{count(listing.data.total)} mã thông báo có bản lưu{listing.data.items.length > 0
            && ` · Đang xem ${count(offset + 1)}–${count(offset + listing.data.items.length)}`}</p>
          {listing.data.summary?.first_date && <p>Ngày đăng {formatDate(listing.data.summary.first_date)} – {formatDate(listing.data.summary.last_date ?? listing.data.summary.first_date)}
            {listing.data.as_of && ` · Bản lưu gần nhất ${formatTime(listing.data.as_of.replace(' ', 'T') + 'Z')}`}</p>}
        </div>
        {listing.data.items.length ? <div className="table-wrap opportunity-table procurement-table">
          <table><thead><tr><th scope="col">Gói thầu</th><th scope="col" aria-sort={sort === 'closing' ? 'ascending' : undefined}>Hạn đóng (giờ VN)</th><th scope="col" className="notice-price">Giá gói thầu</th><th scope="col">Tài liệu</th><th scope="col">Lĩnh vực</th><th scope="col" aria-sort={sort ? undefined : 'descending'}>Ngày đăng</th></tr></thead><tbody>
            {listing.data.items.map(notice => {
              const href = url(params, noticeUrl(notice.code, notice.version))
              return <tr key={notice.code + '/' + notice.version}>
                <th scope="row"><a className="row-link" href={href} onClick={openNotice}>{notice.name}</a>
                  <small>{[notice.code, notice.version === 'unknown' ? 'Chưa rõ phiên bản' : `Bản lưu ${notice.version}`, notice.procuring_entity, notice.province].filter(Boolean).join(' · ')}</small>
                  {notice.fit_reasons?.length ? <small className="fit-reason">{notice.fit_reasons.join(' · ')}</small> : null}
                </th>
                <td><span className="mobile-data-label" aria-hidden="true">Hạn đóng (giờ VN)</span><span className="notice-deadline">{notice.closes_at ? formatTime(notice.closes_at) : 'Chưa có dữ liệu'}</span></td>
                <td className="notice-price"><span className="mobile-data-label" aria-hidden="true">Giá gói thầu</span>{priceLabel(notice)}</td>
                <td><span className="mobile-data-label" aria-hidden="true">Tài liệu</span><span className="document-state" data-readable={notice.sections_saved > 0}>{documentLabel(notice)}</span></td>
                <td><span className="mobile-data-label" aria-hidden="true">Lĩnh vực</span>{notice.sector}</td>
                <td><span className="mobile-data-label" aria-hidden="true">Ngày đăng</span><time dateTime={notice.published_on.slice(0, 10)}>{formatDate(notice.published_on)}</time></td>
              </tr>
            })}
          </tbody></table>
        </div> : <p className="empty">{offset ? 'Trang này không có kết quả.' : isFiltered ? 'Không tìm thấy thông báo phù hợp. Hãy thử thay đổi bộ lọc.' : 'Danh mục chưa có thông báo kèm trích đoạn hoặc tệp lưu.'}</p>}
        {(offset > 0 || offset + limit < listing.data.total) && <div className="actions" aria-label="Phân trang">
          <Button variant="outline" disabled={!offset} onClick={() => applyFilters(filters, Math.max(0, offset - limit))}>Trang trước</Button>
          <Button variant="outline" disabled={offset + limit >= listing.data.total || offset + limit > 100000} onClick={() => applyFilters(filters, offset + limit)}>Trang sau</Button>
        </div>}
      </section>
      <div className="records-actions">
        <a className="row-link" href={'/theo-doi?' + new URLSearchParams({ q: filters.query, province: filters.advanced.get('province') ?? '' })}>Lưu tìm kiếm để theo dõi</a>
        <a className="row-link" href="/ho-so-lien-quan?mode=award">Kết quả đấu thầu</a>
      </div>
    </>}
  </div>
}
