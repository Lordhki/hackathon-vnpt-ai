import { ArrowDownWideNarrow, ArrowLeft, ArrowRight, BriefcaseBusiness, CalendarDays, CheckCircle2, ClipboardCheck, ExternalLink, FileText, Layers3, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { DashboardShell } from './DashboardShell'
import { ProcurementCatalog } from './ProcurementCatalog'
import type { NavigationGroup } from './SidebarNavigation'
import { api, post } from './api'
import type { Benchmark, Budget, Evidence, Field, Portfolio, PublicReading, PublicTender, Reading, Status, Tender, Workspace } from './api'
import '@fontsource/be-vietnam-pro/latin-400.css'
import '@fontsource/be-vietnam-pro/vietnamese-400.css'
import '@fontsource/be-vietnam-pro/latin-600.css'
import '@fontsource/be-vietnam-pro/vietnamese-600.css'
import './styles.css'
import './dashboard.css'

type Page = 'opportunities' | 'capability' | 'portfolio' | 'benchmark'
type Tab = 'Tổng quan' | 'Hồ sơ mời thầu' | 'Minh chứng' | 'Công việc' | 'Đánh giá'
const tabs: Tab[] = ['Tổng quan', 'Hồ sơ mời thầu', 'Minh chứng', 'Công việc', 'Đánh giá']
const groups: readonly NavigationGroup<Page>[] = [
  { id: 'workspace', label: 'Không gian làm việc', items: [
    { id: 'opportunities', label: 'Cơ hội', icon: BriefcaseBusiness },
    { id: 'capability', label: 'Hồ sơ năng lực', icon: FileText },
    { id: 'portfolio', label: 'Danh mục dự thầu', icon: Layers3 },
  ] },
  { id: 'demo', label: 'Trình diễn', items: [{ id: 'benchmark', label: 'Kiểm thử', icon: ClipboardCheck }] },
]
const statusLabels: Record<Status, string> = { verified: 'Đủ minh chứng', pending: 'Cần xác minh', rejected: 'Không đáp ứng' }
const number = (value: number) => new Intl.NumberFormat('vi-VN').format(value)
const money = (value: number) => value >= 1000 ? number(value / 1000) + ' tỷ ₫' : number(value) + ' triệu ₫'
const date = (value: string) => value.split('-').reverse().join('/')
const codes = (ids: string[]) => ids.join(' + ') || 'Chưa có gói khả thi'
const errText = (error: unknown) => error instanceof Error ? error.message : 'Không thể kết nối máy chủ.'
const sourceUrl = (reading: Reading, page: number) => reading.source.url + '#page=' + page

function StatusBadge({ status }: { status: Status }) {
  return <span className={'status ' + status}>{statusLabels[status]}</span>
}
function Section({ title, description, children }: { title: string; description?: string; children?: ReactNode }) {
  return <section className="panel"><div className="panel-heading"><h2>{title}</h2>{description && <p>{description}</p>}</div>{children}</section>
}
function Failure({ message, retry }: { message: string; retry?: () => void }) {
  return <div className="failure" role="alert">{message}{retry && <Button variant="outline" onClick={retry}>Thử lại</Button>}</div>
}

function Opportunities({ tenders, active, open, query, setQuery, filter, setFilter }: {
  tenders: Tender[]; active?: string; open: (id: string) => void; query: string; setQuery: (value: string) => void
  filter: string; setFilter: (value: string) => void
}) {
  const [sortNewest, setSortNewest] = useState(false)
  const visible = tenders.filter(tender => (filter === '' || tender.sector === filter) &&
    (tender.name + ' ' + tender.id).toLocaleLowerCase('vi').includes(query.trim().toLocaleLowerCase('vi')))
    .sort((a, b) => (sortNewest ? -1 : 1) * a.deadline.localeCompare(b.deadline))
  return <>
    <div className="intro"><div><span className="eyebrow">Theo dõi gói thầu</span><h2>Cơ hội dự thầu</h2><p>Xem hạn đóng thầu và tình trạng minh chứng của từng gói.</p></div><CalendarDays size={40} aria-hidden="true" /></div>
    <div className="split">
      <Section title="Danh sách gói thầu">
        <div className="filters"><label className="search"><Search size={17} aria-hidden="true" /><Input aria-label="Tìm gói thầu" type="search" placeholder="Tìm theo tên hoặc mã" value={query} onChange={event => setQuery(event.target.value)} /></label>
          <select aria-label="Lĩnh vực" value={filter} onChange={event => setFilter(event.target.value)}><option value="">Mọi lĩnh vực</option><option>Dịch vụ</option><option>Hàng hóa</option></select></div>
        <div className="table-wrap opportunity-table"><table><thead><tr><th>Gói thầu</th><th><button className="text-action" onClick={() => setSortNewest(!sortNewest)}>Đóng thầu <ArrowDownWideNarrow size={14} /></button></th><th>Giá trị</th><th>Tình trạng</th></tr></thead>
          <tbody>{visible.map(t => <tr key={t.id} className={t.id === active ? 'selected' : ''}>
            <th scope="row"><button className="row-link" onClick={() => open(t.id)}>{t.name}</button><small>Gói {t.id} · {t.sector}</small></th><td>{date(t.deadline)}</td><td>{money(t.value)}</td><td><StatusBadge status={t.status} /></td>
          </tr>)}</tbody></table></div>
        {!visible.length && <p role="status" className="empty">Không tìm thấy gói thầu phù hợp.</p>}
      </Section>
      <aside className="dashboard-side">
        <Section title="Sắp đóng thầu">{[...tenders].sort((a, b) => a.deadline.localeCompare(b.deadline)).slice(0, 2).map(t => <button className="side-item" key={t.id} onClick={() => open(t.id)}><span><small>{date(t.deadline)}</small>{t.name}</span><ArrowRight size={16} /></button>)}</Section>
        <Section title="Cần bổ sung">{tenders.filter(t => t.status !== 'verified').length
          ? tenders.filter(t => t.status !== 'verified').map(t => <button key={t.id} className="side-item" onClick={() => open(t.id)}>Gói {t.id} <ArrowRight size={16} /></button>)
          : <p className="empty"><CheckCircle2 size={17} /> Hồ sơ mẫu đã đủ minh chứng.</p>}</Section>
      </aside>
    </div>
  </>
}

function PublicCatalog({ tenders, query, setQuery, filter, setFilter, active, open }: {
  tenders: PublicTender[]; query: string; setQuery: (value: string) => void
  filter: string; setFilter: (value: string) => void; active?: string; open: (id: string) => void
}) {
  const sectors = [...new Set(tenders.map(tender => tender.sector))]
  const search = query.trim().toLocaleLowerCase('vi')
  const visible = tenders.filter(tender => (!filter || tender.sector === filter) &&
    [tender.name, tender.id, tender.notice, tender.edition].some(value => value?.toLocaleLowerCase('vi').includes(search)))
  return <>
    <div className="intro"><div><span className="eyebrow">Công nghệ thông tin</span><h2>Cơ hội dự thầu</h2><p>Tra cứu hồ sơ công khai theo gói thầu.</p></div><CalendarDays size={40} aria-hidden="true" /></div>
    <div className="split">
      <Section title="Danh sách gói thầu">
        <div className="filters"><label className="search"><Search size={17} aria-hidden="true" /><Input aria-label="Tìm gói công khai" type="search" placeholder="Tìm theo tên, mã hoặc kỳ hồ sơ" value={query} onChange={event => setQuery(event.target.value)} /></label>
          <select aria-label="Nhóm công nghệ thông tin" value={filter} onChange={event => setFilter(event.target.value)}><option value="">Mọi nhóm</option>{sectors.map(sector => <option key={sector}>{sector}</option>)}</select></div>
        <div className="table-wrap opportunity-table"><table><thead><tr><th>Gói thầu</th><th>Nhóm</th><th>Kỳ hồ sơ</th><th>Nguồn</th></tr></thead><tbody>
          {visible.map(tender => <tr key={tender.id} className={tender.id === active ? 'selected' : ''}><th scope="row"><button className="row-link" onClick={() => open(tender.id)}>{tender.name}<small>{tender.notice ?? tender.id}</small></button></th><td>{tender.sector}</td><td>{tender.edition}</td><td><a className="row-link" href={tender.url} target="_blank" rel="noreferrer" aria-label={'PDF gốc · ' + tender.name}>PDF <ExternalLink size={13} /></a></td></tr>)}
        </tbody></table></div>
        {!visible.length && <p role="status" className="empty">Không tìm thấy gói thầu phù hợp.</p>}
      </Section>
      <aside className="dashboard-side"><Section title="Phạm vi nguồn"><div className="metrics"><div>Hồ sơ thật<strong>{tenders.length}</strong></div><div>Nhóm<strong>{sectors.length}</strong></div></div><p className="empty">Hồ sơ lưu trữ, dùng để khảo sát và kiểm thử.</p></Section></aside>
    </div>
  </>
}

function PublicTenderSpace({ tender, back }: { tender: PublicTender; back: () => void }) {
  const [reading, setReading] = useState<PublicReading>()
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<string>()
  const [tab, setTab] = useState<'overview' | 'reading'>('overview')
  function load() {
    setError('')
    api<PublicReading>('public-tenders/' + tender.id + '/reading').then(setReading).catch(error => setError(errText(error)))
  }
  useEffect(load, [tender.id])
  const field = reading?.fields.find(item => item.key === selected)
  const page = field?.page ?? tender.page
  return <>
    <Button variant="ghost" onClick={back}><ArrowLeft size={17} /> Về danh sách</Button>
    <div className="intro compact"><div><span className="eyebrow">{tender.sector} · {tender.edition}</span><h2>{tender.name}</h2><p>{tender.publisher}</p></div></div>
    <nav className="tabs" aria-label="Hồ sơ công khai"><button aria-current={tab === 'overview' ? 'page' : undefined} onClick={() => setTab('overview')}>Tổng quan</button><button aria-current={tab === 'reading' ? 'page' : undefined} onClick={() => setTab('reading')}>Hồ sơ mời thầu</button></nav>
    {tab === 'overview' ? <Section title="Thông tin hồ sơ công khai"><div className="metrics"><div>Mã E-TBMT<strong>{tender.notice ?? 'PDF không ghi'}</strong></div><div>Kỳ hồ sơ<strong>{tender.edition}</strong></div><div>Số trang<strong>{tender.pages}</strong></div></div>
      <div className="actions"><Button onClick={() => setTab('reading')}>Đọc hồ sơ <ArrowRight size={16} /></Button><a className="row-link" href={tender.url + '#page=' + tender.overviewPage} target="_blank" rel="noreferrer">Mở bìa PDF gốc</a></div>
    </Section> : <Section title="Hồ sơ nguồn">
      {error && <Failure message={error} retry={load} />}
      {tender.warning && <p role="note" className="failure">{tender.warning}</p>}
      <div className="reader"><div className="document"><div className="document-meta"><FileText size={17} /> Trang {page}<a href={tender.url + '#page=' + page} target="_blank" rel="noreferrer">Mở PDF gốc <ExternalLink size={14} /></a></div>
        <div className="document-page"><img alt={`Ảnh trang ${page} của hồ sơ công khai`} src={`/api/public-tenders/${tender.id}/preview/${page}`} /></div>
        {field && <blockquote>{field.text}</blockquote>}</div>
        <div className="field-list">
          {!reading && !error && <p role="status">Đang đọc tài liệu…</p>}
          {reading && !reading.fields.length && <p role="status" className="empty">Bộ đọc chưa tìm thấy giá trị cụ thể trong phạm vi trích xuất.</p>}
          {reading?.fields.map(item => <button className={'field-option ' + (item.key === field?.key ? 'selected' : '')} key={item.key} onClick={() => setSelected(item.key)}>{item.label}<small>{number(item.value)} {item.unit} · Trang {item.page} · {item.method}</small></button>)}
        </div>
      </div>
    </Section>}
  </>
}

function Reader() {
  const [reading, setReading] = useState<Reading>()
  const [selected, setSelected] = useState<string>()
  const [showEvidence, setShowEvidence] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  function load() {
    setError('')
    api<Reading>('reading').then(setReading).catch(error => setError(errText(error)))
  }
  useEffect(load, [])
  const field = reading?.fields.find(item => item.key === selected) ?? reading?.fields[0]
  const sourcePage = showEvidence ? reading?.source.evidencePage : field?.page
  async function edit(event: FormEvent<HTMLFormElement>, field: Field) {
    event.preventDefault()
    const value = Number(new FormData(event.currentTarget).get('value'))
    setBusy(true)
    setError('')
    try { setReading(await api<Reading>('reading/' + field.key, post({ value }, 'PATCH'))) }
    catch (error) { setError(errText(error)) }
    finally { setBusy(false) }
  }
  return <Section title="Hồ sơ nguồn" description="Tài liệu công khai dùng tham chiếu cho bộ gói mô phỏng.">
    {error && <Failure message={error} retry={load} />}
    {!reading && !error && <p role="status">Đang đọc tài liệu…</p>}
    {reading && <>
      <p className="source-name">{reading.source.name} · <a target="_blank" rel="noreferrer" href={sourceUrl(reading, reading.source.evidencePage)}>Hợp đồng tương tự, trang {reading.source.evidencePage} <ExternalLink size={13} /></a></p>
      {field ? <div className="reader">
        <div className="document"><div className="document-meta"><FileText size={17} /> Trang {sourcePage}<a href={sourceUrl(reading, sourcePage ?? field.page)} target="_blank" rel="noreferrer">Mở PDF gốc <ExternalLink size={14} /></a></div>
          <div className="document-page"><img alt={`Ảnh trang ${sourcePage} của hồ sơ nguồn`} src={`/api/reference-preview/${sourcePage}`} /></div>
          <blockquote>{showEvidence ? "Đối chiếu hợp đồng tương tự và tài liệu chứng minh tại trang 27." : field.text}</blockquote>
        </div>
        <div><div className="field-list">{reading.fields.map(item => <button className={'field-option ' + (item.key === field.key ? 'selected' : '')} key={item.key} onClick={() => { setSelected(item.key); setShowEvidence(false) }}>{item.label}<small>Trang {item.page} · {item.method}</small></button>)}<button className="field-option" onClick={() => setShowEvidence(true)}>Hợp đồng tương tự<small>Trang {reading.source.evidencePage} · Tham chiếu</small></button></div>
          {!showEvidence && <form className="edit-form" key={field.key + field.value} onSubmit={event => void edit(event, field)}><label>Giá trị ({field.unit})<Input name="value" type="number" required min={0} max={10 ** 12} defaultValue={field.value} /></label><Button type="submit" disabled={busy}>Lưu điều chỉnh</Button></form>}</div>
      </div> : <p className="empty">Chưa tìm thấy trường có giá trị cụ thể. Mở PDF gốc để đối chiếu.</p>}
    </>}
  </Section>
}

function TenderSpace({ tender, evidence, back, change, busy, error, showPortfolio, tab, setTab }: {
  tender: Tender; evidence: Evidence; back: () => void; change: (id: string, status: Status) => void; busy: boolean
  error: string; showPortfolio: () => void; tab: Tab; setTab: (tab: Tab) => void
}) {
  return <>
    <Button variant="ghost" onClick={back}><ArrowLeft size={17} /> Về danh sách</Button>
    <div className="intro compact"><div><span className="eyebrow">Gói {tender.id} · {tender.sector}</span><h2>{tender.name}</h2><p>Đóng thầu {date(tender.deadline)}</p></div><StatusBadge status={tender.status} /></div>
    <nav className="tabs" aria-label="Không gian gói thầu">{tabs.map(item => <button key={item} aria-current={tab === item ? 'page' : undefined} onClick={() => setTab(item)}>{item}</button>)}</nav>
    {tab === 'Tổng quan' && <Section title="Thông tin gói thầu"><div className="metrics"><div>Giá trị gói<strong>{money(tender.value)}</strong></div><div>Giờ chuẩn bị<strong>{tender.hours} giờ</strong></div><div>Vốn dự kiến<strong>{money(tender.capital)}</strong></div></div><Button onClick={() => setTab('Minh chứng')}>Rà minh chứng <ArrowRight size={16} /></Button></Section>}
    {tab === 'Hồ sơ mời thầu' && <Reader />}
    {tab === 'Minh chứng' && <Section title="Đối chiếu năng lực" description="Điều kiện và chứng từ của gói mô phỏng.">
      <div className="evidence-box"><div><small>{evidence.id} · Chứng từ mẫu</small><h3>{evidence.name}</h3><p>Gói liên quan: {evidence.tenders.join(', ')}</p></div><StatusBadge status={evidence.status} /></div>
      <div className="actions"><Button variant="outline" onClick={() => setTab('Hồ sơ mời thầu')}>Xem điều khoản tham chiếu</Button>
        {(['pending', 'verified', 'rejected'] as const).filter(status => status !== evidence.status).map(status => <Button key={status} variant={status === 'pending' ? 'default' : 'outline'} disabled={busy} onClick={() => change(evidence.id, status)}>{status === 'verified' ? 'Xác nhận đủ minh chứng' : statusLabels[status]}</Button>)}</div>
      {error && <Failure message={error} />}
    </Section>}
    {tab === 'Công việc' && <Section title="Công việc cần xử lý">{tender.status === 'verified' ? <p className="empty">Không có việc cần bổ sung.</p> : <button className="side-item" onClick={() => setTab('Minh chứng')}>Rà soát {evidence.name.toLocaleLowerCase('vi')} <ArrowRight size={16} /></button>}</Section>}
    {tab === 'Đánh giá' && <Section title={tender.status === 'verified' ? 'Đề xuất theo gói' : tender.status === 'pending' ? 'Chờ xác minh' : 'Đề xuất bỏ qua'} description={tender.status === 'verified' ? 'Gói đủ minh chứng để xét trong danh mục.' : 'Điều kiện bắt buộc chưa được xác nhận đạt.'}><div className="actions"><Button variant="outline" onClick={() => setTab('Minh chứng')}>Xem căn cứ</Button><Button onClick={showPortfolio}>Xem danh mục <ArrowRight size={16} /></Button></div></Section>}
  </>
}

function PortfolioView({ budget, setBudget, result, error, retry, busy, open }: {
  budget: Budget; setBudget: (budget: Budget) => void; result?: Portfolio; error: string
  retry: () => void; busy: boolean; open: (id: string, tab: Tab) => void
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBudget({ hours: Number(data.get('hours')), capital: Number(data.get('capital')) })
  }
  return <>
    <Section title="Nguồn lực dự thầu"><form className="budget" key={budget.hours + '/' + budget.capital} onSubmit={submit}>
      <label>Quỹ giờ<Input name="hours" type="number" min={0} max={10000} defaultValue={budget.hours} required /></label>
      <label>Hạn mức vốn (triệu ₫)<Input name="capital" type="number" min={0} max={10000000} defaultValue={budget.capital} required /></label>
      <Button type="submit" disabled={busy}>Tính danh mục</Button></form></Section>
    {error && <Failure message={error} retry={retry} />}
    {busy && <p role="status">Đang tính danh mục…</p>}
    {result && <>
      <div className="comparison" aria-live="polite">{([['Danh mục đề xuất', result.optimal], ['Ưu tiên gói lớn', result.baseline]] as const).map(([label, choice]) =>
        <Section title={label} key={label}><p className="selection">{codes(choice.ids)}</p><div className="metrics"><div>Giá trị cơ hội<strong>{money(choice.value)}</strong></div><div>Giờ sử dụng<strong>{choice.hours} giờ</strong></div><div>Vốn sử dụng<strong>{money(choice.capital)}</strong></div></div></Section>)}</div>
      <Section title="Căn cứ theo gói">{Object.entries(result.reasons).map(([id, reason]) => <button className="side-item" key={id} onClick={() => open(id, 'Đánh giá')}><span><strong>Gói {id}</strong><small>{reason}</small></span><ArrowRight size={16} /></button>)}</Section>
    </>}
  </>
}

function Benchmarks({ open }: { open: (id: string, tab: Tab) => void }) {
  const [selected, setSelected] = useState<string>()
  const [result, setResult] = useState<Benchmark>()
  const [error, setError] = useState('')
  function load() {
    setError('')
    api<Benchmark>('benchmark').then(setResult).catch(error => setError(errText(error)))
  }
  useEffect(load, [])
  if (error) return <Failure message={error} retry={load} />
  if (!result) return <p role="status">Đang tải kết quả kiểm thử…</p>
  const sample = result.portfolio.find(row => row.id === selected)
  return <>
    <Section title="Trích xuất hồ sơ" description="Trường bảo đảm dự thầu do bộ quy tắc tự đọc.">
      <div className="table-wrap"><table><thead><tr><th>Nguồn</th><th>Đáp án</th><th>Đúng</th><th>Sai</th><th>Bỏ sót</th><th>Đúng trang</th></tr></thead><tbody>
        {result.reading.map(row => <tr key={row.source}><th><a className="row-link" href={row.url + "#page=" + row.page} target="_blank" rel="noreferrer">{row.source}</a><small>{row.split === "evaluation" ? "Tập giữ riêng" : "Tập phát triển"}</small></th><td>{row.expected}</td><td>{row.correct}</td><td>{row.wrong}</td><td>{row.missed}</td><td>{row.pageCorrect}</td></tr>)}</tbody></table></div>
      <Button variant="outline" onClick={() => open('B', 'Hồ sơ mời thầu')}>Mở tài liệu minh họa</Button>
    </Section>
    <Section title="Tập hồ sơ công nghệ thông tin" description="Đối chiếu trường bảo đảm dự thầu và trường không có giá trị cụ thể trong PDF.">
      <div className="table-wrap"><table><thead><tr><th>Hồ sơ</th><th>Đúng</th><th>Trích sai</th><th>Bỏ sót</th><th>Đúng trang</th><th>Để trống đúng</th></tr></thead><tbody>
        {result.publicReading.map(row => <tr key={row.id}><th><button className="row-link" onClick={() => open(row.id, 'Tổng quan')}>{row.source}</button><small>{row.edition}</small></th><td>{row.correct}/{row.expected}</td><td>{row.wrong}</td><td>{row.missed}</td><td>{row.pageCorrect}</td><td>{row.blankCorrect}/{row.blankExpected}</td></tr>)}
      </tbody></table></div>
    </Section>
    <Section title="So sánh danh mục" description="Các kịch bản mô phỏng từ bốn gói A–D.">
      <div className="table-wrap"><table><thead><tr><th>Kịch bản</th><th>Đề xuất</th><th>Ưu tiên gói lớn</th><th>Đối chứng</th></tr></thead><tbody>
        {result.portfolio.map(row => <tr key={row.id}><th><button className="row-link" onClick={() => setSelected(row.id)}>{row.id} · {row.hours} giờ</button></th><td>{codes(row.optimal.ids)} · {money(row.optimal.value)}</td><td>{codes(row.baseline.ids)} · {money(row.baseline.value)}</td><td>{row.passed ? 'Khớp' : 'Sai'}</td></tr>)}</tbody></table></div>
    </Section>
    {sample && <Section title={sample.id + ' · Chi tiết lần chạy'} description="Kết quả đã lưu từ bộ kiểm thử độc lập.">
      <div className="metrics"><div>Quỹ giờ<strong>{sample.hours} giờ</strong></div><div>Hạn mức vốn<strong>{money(sample.capital)}</strong></div><div>Vi phạm<strong>{sample.violations}</strong></div></div>
      <p>Danh mục: {codes(sample.optimal.ids)}. {sample.excluded && 'Tạm giữ gói ' + sample.excluded + ' do thiếu minh chứng.'}</p>
      {sample.excluded && <Button variant="outline" onClick={() => open(sample.excluded, 'Hồ sơ mời thầu')}>Xem hồ sơ tham chiếu</Button>}
    </Section>}
  </>
}

function App() {
  const [page, setPage] = useState<Page>('opportunities')
  const [active, setActive] = useState<string>()
  const [detail, setDetail] = useState<string>(() => new URLSearchParams(location.search).get('goi') ?? '')
  const [tab, setTab] = useState<Tab>('Tổng quan')
  const [dataset, setDataset] = useState<'procurement' | 'public' | 'simulation'>('procurement')
  const [publicTenders, setPublicTenders] = useState<PublicTender[]>()
  const [publicError, setPublicError] = useState('')
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('')
  const [workspace, setWorkspace] = useState<Workspace>()
  const [error, setError] = useState('')
  const [reviewError, setReviewError] = useState('')
  const [saving, setSaving] = useState(false)
  const [budget, setBudget] = useState<Budget>({ hours: 280, capital: 2000 })
  const [portfolio, setPortfolio] = useState<Portfolio>()
  const [portfolioError, setPortfolioError] = useState('')
  const [busy, setBusy] = useState(false)
  const [revision, reloadPortfolio] = useState(0)
  function load() {
    setError('')
    api<Workspace>('workspace').then(setWorkspace).catch(error => setError(errText(error)))
  }
  useEffect(load, [])
  function loadPublic() {
    setPublicError('')
    api<PublicTender[]>('public-tenders').then(setPublicTenders).catch(error => setPublicError(errText(error)))
  }
  useEffect(loadPublic, [])
  useEffect(() => {
    if (page !== 'portfolio') return
    const request = new AbortController()
    setBusy(true)
    setPortfolio(undefined)
    setPortfolioError('')
    api<Portfolio>('portfolio', { ...post(budget), signal: request.signal }).then(setPortfolio)
      .catch(error => { if (!request.signal.aborted) setPortfolioError(errText(error)) })
      .finally(() => { if (!request.signal.aborted) setBusy(false) })
    return () => request.abort()
  }, [page, budget, revision])
  function navigate(next: Page) {
    setDetail('')
    setPage(next)
    history.replaceState(null, '', location.pathname)
    dispatchEvent(new PopStateEvent('popstate'))
  }
  function open(id: string, tab: Tab = 'Tổng quan') {
    setActive(id)
    setDetail(id)
    setPage('opportunities')
    setTab(tab)
    history.replaceState(null, '', '?goi=' + encodeURIComponent(id))
    window.scrollTo(0, 0)
  }
  async function change(id: string, status: Status) {
    setReviewError('')
    setSaving(true)
    try { setWorkspace(await api<Workspace>('evidence/' + id, post({ status }, 'PATCH'))) }
    catch (error) { setReviewError(errText(error)) }
    finally { setSaving(false) }
  }
  const tender = workspace?.tenders.find(t => t.id === detail)
  const publicTender = publicTenders?.find(t => t.id === detail)
  const showPublic = page === 'opportunities' && !tender && (publicTender || dataset !== 'simulation')
  const showCatalog = page === 'opportunities' && !detail && dataset === 'procurement'
  const datasetPicker = <div className="actions" aria-label="Bộ dữ liệu">
    {([['procurement', 'Cơ hội công khai'], ['public', 'Hồ sơ công khai'], ['simulation', 'Gói mô phỏng']] as const).map(([value, label]) =>
      <Button key={value} variant={dataset === value ? 'default' : 'outline'} aria-pressed={dataset === value} onClick={() => { setDataset(value); setFilter(''); setQuery('') }}>{label}</Button>
    )}
  </div>
  const evidence = workspace?.evidence.find(e => e.id === tender?.evidence)
  return <DashboardShell brand="BidSphere" groups={groups} active={page} onNavigate={navigate}
    themeStorageKey="bidsphere-theme" toolbar={<Badge variant="outline" className="demo-badge">{showPublic ? "Dữ liệu công khai" : page === "benchmark" ? "Kiểm thử" : "Dữ liệu mô phỏng"}</Badge>}>
    <div className="workspace">
      {showCatalog ? <ProcurementCatalog controls={datasetPicker} /> : <>
      {page === 'opportunities' && !detail && datasetPicker}
      {error && <Failure message={error} retry={load} />}
      {!workspace && !error && <p role="status">Đang tải dữ liệu…</p>}
      {workspace && <>
        {page === 'opportunities' && <>
          {publicTender ? <PublicTenderSpace key={publicTender.id} tender={publicTender} back={() => { setDataset('public'); navigate('opportunities') }} />
            : tender && evidence ? <TenderSpace tender={tender} evidence={evidence} back={() => { setDataset('simulation'); navigate('opportunities') }} change={(id, status) => void change(id, status)} busy={saving} error={reviewError} showPortfolio={() => navigate('portfolio')} tab={tab} setTab={setTab} />
            : dataset === 'simulation' ? <Opportunities tenders={workspace.tenders} active={active} open={open} query={query} setQuery={setQuery} filter={filter} setFilter={setFilter} />
            : publicError ? <Failure message={publicError} retry={loadPublic} />
            : publicTenders ? <PublicCatalog tenders={publicTenders} active={active} open={open} query={query} setQuery={setQuery} filter={filter} setFilter={setFilter} />
            : <p role="status">Đang tải hồ sơ công khai…</p>}
        </>}
        {page === 'capability' && <Section title="Tài liệu doanh nghiệp" description="Chứng từ mô phỏng và các gói sử dụng chung.">{workspace.evidence.map(item => <div className="evidence-box" key={item.id}><div><small>{item.id}</small><h3>{item.name}</h3><div className="actions">{item.tenders.map(id => <Button key={id} variant="outline" size="sm" onClick={() => open(id, 'Minh chứng')}>Gói {id}</Button>)}</div></div><StatusBadge status={item.status} /></div>)}</Section>}
        {page === 'portfolio' && <PortfolioView budget={budget} setBudget={setBudget} result={portfolio} error={portfolioError} retry={() => reloadPortfolio(value => value + 1)} busy={busy} open={open} />}
        {page === 'benchmark' && <Benchmarks open={open} />}
      </>}
      </>}
    </div>
  </DashboardShell>
}
const root = document.getElementById('root')
if (!root) throw new Error('Không tìm thấy phần tử gốc.')
createRoot(root).render(<App />)
