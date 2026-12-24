import { ArrowLeft, ExternalLink, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { MouseEvent, ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from './api'

type Notice = {
  code: string
  version: string
  name: string
  sector: string
  published_on: string
  collected_at: string
  procuring_entity: string | null
  has_hsmt_index: number
}
type Material = {
  item_key: string
  label: string
  source_url: string | null
  downloaded: number
  text_saved: number
  is_award_decision: boolean
}
type NoticeDetail = Notice & {
  materials: Material[]
  official_url: string | null
  bid_form: string | null
  is_online: number | null
}
type Listing = { items: Notice[]; total: number }

const sectors = ['Hàng hóa', 'Xây lắp', 'Tư vấn', 'Phi tư vấn']
const limit = 30
const detailPath = (code: string, version: string) =>
  'procurement/notices/' + [code, version].map(encodeURIComponent).join('/')
const formatDate = (value: string) => value.slice(0, 10).split('-').reverse().join('/')
const locationParams = () => new URLSearchParams(location.search)
const url = (params: URLSearchParams) => location.pathname + (params.size ? '?' + params : '')
const officialSearch = 'https://muasamcong.mof.gov.vn/web/guest/contractor-selection'

function useProcurement<T>(path: string | null) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>()
  useEffect(() => {
    if (!path) return
    const request = new AbortController()
    api<T>(path, { signal: request.signal })
      .then(data => { if (!request.signal.aborted) setResult({ path, data }) })
      .catch(error => {
        if (!request.signal.aborted) setResult({ path, error: error.message })
      })
    return () => request.abort()
  }, [path, revision])
  return {
    ...(!path || result?.path !== path ? {} : result),
    retry: () => { setResult(undefined); setRevision(value => value + 1) },
  }
}

function LoadState({ error, retry }: { error?: string; retry: () => void }) {
  return error
    ? <div className="failure" role="alert">{error}<Button variant="outline" onClick={retry}>Thử lại</Button></div>
    : <p className="empty" role="status">Đang tải dữ liệu…</p>
}

function SourceLink({ href, children }: { href: string; children: ReactNode }) {
  return <a className="row-link procurement-link" href={href} target="_blank" rel="noreferrer">{children} <ExternalLink size={14} aria-hidden="true" /></a>
}

function NoticeDocuments({ notice, path }: { notice: NoticeDetail; path: string }) {
  const [selected, setSelected] = useState<Material>()
  const materialPath = selected ? path + '/materials/' + encodeURIComponent(selected.item_key) : null
  const reading = useProcurement<{ text: string; page?: number }>(materialPath && materialPath + '/content')
  const sections = notice.materials.filter(item => !item.item_key.startsWith('attachment:'))
  const files = notice.materials.filter(item => item.item_key.startsWith('attachment:'))
  return <div className="panel procurement-documents">
    {!sections.some(item => item.text_saved) && <p className="empty">
      {notice.is_online === 0
        ? 'Gói lựa chọn nhà thầu không qua mạng. BidSphere chưa có nội dung E-HSMT để đọc.'
        : 'BidSphere chưa lưu được nội dung E-HSMT của gói này.'}
    </p>}
    <section aria-labelledby="notice-content">
      <h3 id="notice-content">Nội dung hồ sơ</h3>
      {sections.length ? <ul>{sections.map(item => <li key={item.item_key}>
        {item.text_saved
          ? <button className="row-link" aria-expanded={selected?.item_key === item.item_key} onClick={() => setSelected(selected?.item_key === item.item_key ? undefined : item)}>{item.label}</button>
          : <>{item.label}<small>Chưa có nội dung đã lưu</small></>}
        {selected?.item_key === item.item_key && (reading.data
          ? <div className="procurement-excerpt"><small>Bản trích từ nguồn{reading.data.page != null && ` · Trang nội dung ${reading.data.page}`}</small><p>{reading.data.text}</p></div>
          : <LoadState {...reading} />)}
      </li>)}</ul> : null}
    </section>
    <section aria-labelledby="notice-files">
      <h3 id="notice-files">Tệp đính kèm</h3>
      {files.length ? <ul>{files.map(item => <li className="procurement-file" key={item.item_key}>
        <span>
          {item.downloaded ? <SourceLink href={'/api/' + path + '/materials/' + encodeURIComponent(item.item_key) + '/file'}>{item.label}</SourceLink> : item.label}
          <small>{item.is_award_decision ? 'Quyết định phê duyệt kết quả lựa chọn nhà thầu' : item.downloaded ? 'Có bản lưu' : 'Chưa có bản lưu'}</small>
        </span>
        <div className="actions">
          {item.source_url && <SourceLink href={item.source_url}>Mở tệp trên Mua sắm công<span className="sr-only"> · {item.label}</span></SourceLink>}
        </div>
      </li>)}</ul> : <p className="empty">Chưa có tệp đính kèm trong bản thu thập.</p>}
    </section>
  </div>
}

function NoticeSpace({ code, version, back }: { code: string; version: string; back: () => void }) {
  const path = detailPath(code, version)
  const detail = useProcurement<NoticeDetail>(path)
  const [tab, setTab] = useState<'overview' | 'documents'>('overview')
  const notice = detail.data
  return <>
    <div className="actions"><Button variant="ghost" onClick={back}><ArrowLeft size={17} /> Về danh sách</Button></div>
    {!notice ? <LoadState {...detail} /> : <>
      <div className="intro compact procurement-title"><div><span className="eyebrow">{notice.code} · {notice.sector}</span><h2>{notice.name}</h2></div></div>
      <div className="actions">
        {notice.official_url && <SourceLink href={notice.official_url}>Mở gói trên Mua sắm công</SourceLink>}
        <SourceLink href={officialSearch}>Tra mã {notice.code} trên Mua sắm công</SourceLink>
      </div>
      <nav className="tabs" aria-label="Chi tiết gói thầu">
        <button aria-current={tab === 'overview' ? 'page' : undefined} onClick={() => setTab('overview')}>Tổng quan</button>
        <button aria-current={tab === 'documents' ? 'page' : undefined} onClick={() => setTab('documents')}>{notice.is_online === 0 ? 'Tài liệu' : 'Hồ sơ mời thầu'}</button>
      </nav>
      {tab === 'overview' ? <section className="panel">
        <div className="panel-heading"><h2>Thông tin gói thầu</h2></div>
        <dl className="metrics">
          <div><dt>Ngày đăng</dt><dd>{formatDate(notice.published_on)}</dd></div>
          <div><dt>Phiên bản</dt><dd>{notice.version === 'unknown' ? 'Chưa xác minh' : notice.version}</dd></div>
          <div><dt>BidSphere thu thập</dt><dd>{new Date(notice.collected_at.replace(' ', 'T') + 'Z').toLocaleString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh' })}</dd></div>
          {notice.bid_form && <div><dt>Hình thức lựa chọn</dt><dd>{notice.bid_form}</dd></div>}
          {notice.procuring_entity && <div><dt>Bên mời thầu</dt><dd>{notice.procuring_entity}</dd></div>}
        </dl>
        <div className="actions"><Button onClick={() => setTab('documents')}>Xem tài liệu ({notice.materials.length})</Button></div>
      </section> : <NoticeDocuments notice={notice} path={path} />}
    </>}
  </>
}

export function ProcurementCatalog({ controls }: { controls: ReactNode }) {
  const [params, setParams] = useState(locationParams)
  const code = params.get('tbmt')
  const version = params.get('phien-ban')
  const query = params.get('q') ?? ''
  const sector = params.get('linh-vuc') ?? ''
  const offset = Math.min(100000, Math.max(0, parseInt(params.get('offset') ?? '0', 10) || 0))
  const filters = new URLSearchParams({ q: query, limit: String(limit), offset: String(offset) })
  if (sector) filters.set('sector', sector)
  const listing = useProcurement<Listing>('procurement/notices?' + filters)

  useEffect(() => {
    function onPopState() {
      setParams(locationParams())
    }
    addEventListener('popstate', onPopState)
    return () => removeEventListener('popstate', onPopState)
  }, [])
  function applyFilters(q: string, nextSector: string, nextOffset = 0) {
    const next = new URLSearchParams()
    if (q) next.set('q', q)
    if (nextSector) next.set('linh-vuc', nextSector)
    if (nextOffset) next.set('offset', String(nextOffset))
    history.replaceState(null, '', url(next))
    setParams(next)
  }
  function openNotice(event: MouseEvent<HTMLAnchorElement>, next: URLSearchParams) {
    if (event.button || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return
    event.preventDefault()
    history.replaceState({ noticeListScroll: window.scrollY }, '')
    history.pushState({ fromNoticeList: true }, '', url(next))
    setParams(next)
    window.scrollTo(0, 0)
  }
  function back() {
    if (history.state?.fromNoticeList) {
      history.back()
    } else {
      applyFilters(query, sector, offset)
    }
  }
  useEffect(() => {
    if (!code && listing.data && history.state?.noticeListScroll != null) {
      window.scrollTo(0, history.state.noticeListScroll)
    }
  }, [code, listing.data])

  if (code && version) return <NoticeSpace key={code + '/' + version} code={code} version={version} back={back} />
  return <>
    {controls}
    <section className="panel procurement-catalog">
      <div className="panel-heading"><h2>Thông báo mời thầu</h2></div>
      <div className="filters">
        <label className="search"><Search size={17} aria-hidden="true" /><Input aria-label="Tìm theo tên hoặc mã TBMT" type="search" maxLength={200} placeholder="Tìm theo tên hoặc mã TBMT" value={query} onChange={event => applyFilters(event.target.value, sector)} /></label>
        <select aria-label="Lĩnh vực" value={sector} onChange={event => applyFilters(query, event.target.value)}>
          <option value="">Mọi lĩnh vực</option>{sectors.map(value => <option key={value}>{value}</option>)}
        </select>
      </div>
      {!listing.data ? <LoadState {...listing} /> : <>
        <p className="empty" role="status">{listing.data.total} gói thầu</p>
        {listing.data.items.length ? <div className="table-wrap opportunity-table procurement-table">
          <table><thead><tr><th>Gói thầu</th><th>Lĩnh vực</th><th>Ngày đăng</th></tr></thead><tbody>
            {listing.data.items.map(notice => {
              const next = new URLSearchParams(params)
              next.set('tbmt', notice.code)
              next.set('phien-ban', notice.version)
              return <tr key={notice.code + '/' + notice.version}>
                <th scope="row"><a className="row-link" href={url(next)} onClick={event => openNotice(event, next)}>{notice.name}</a><small>{notice.code}</small></th>
                <td>{notice.sector}</td><td>{formatDate(notice.published_on)}</td>
              </tr>
            })}
          </tbody></table>
        </div> : <div className="actions"><p className="empty">{offset ? 'Trang này không có kết quả.' : 'Không tìm thấy gói thầu phù hợp.'}</p>{(query || sector || offset > 0) && <Button variant="outline" onClick={() => applyFilters('', '')}>Xóa bộ lọc</Button>}</div>}
        {(offset > 0 || offset + limit < listing.data.total) && <div className="actions" aria-label="Phân trang">
          <Button variant="outline" disabled={!offset} onClick={() => applyFilters(query, sector, Math.max(0, offset - limit))}>Trang trước</Button>
          <Button variant="outline" disabled={offset + limit >= listing.data.total || offset + limit > 100000} onClick={() => applyFilters(query, sector, offset + limit)}>Trang sau</Button>
        </div>}
      </>}
    </section>
  </>
}
