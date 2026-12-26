import { ArrowLeft, ExternalLink } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from './api'
import { jsonRequest, savedQuery, useBidData } from './bidApi'
import { caseUrl, noticeUrl } from './routes'
import { formatCompactVnd, formatPrice, formatTime, noticeTime } from './procurementFormat'
import type { Profile } from './pages/ho-so-nang-luc/Capability'

const requirementNames = {
  revenue: 'Doanh thu bình quân', contract: 'Hợp đồng tương tự', personnel: 'Nhân sự chủ chốt',
  security: 'Bảo đảm dự thầu', technical: 'Yêu cầu kỹ thuật', documents: 'Tài liệu và biểu mẫu',
}
type RequirementKey = keyof typeof requirementNames
type Task = { requirement: RequirementKey; owner: string; due_on: string | null; done: number; revision: number }
type Source = { label: string; location: string; page: number | null; quote: string; link: string; item_key: string }
type Proof = { id: number; title: string; holder: string; value_vnd: number | null; usable: boolean; reason: string; link: string | null }
type Requirement = {
  key: RequirementKey; label: string
  state: 'missing_source' | 'not_required' | 'review' | 'below' | 'declared' | 'value_met' | 'missing_profile'
  minimum: number | null; provided: number | null; provided_by: 'proof' | 'profile' | null
  conflict?: boolean; sources: Source[]; proofs: Proof[]; gap: string; confirmation: string
}
type Decision = 'go' | 'no_go' | 'review'
type Review = { decision: Decision; note: string; updated_at: string; reviewer: string; revision: string }
type Analysis = {
  name: string; closes_at: string | null; requirements: Requirement[]; suggestion: 'no_go' | 'review'
  eligibility: 'open' | 'closed' | 'unknown'; fingerprint: string; base_fingerprint: string
  review: Review | null; stale: boolean; go_available: boolean; newer_saved: string | null
  read_blocks: number; notes: string[]; tasks: Task[]; review_history?: Omit<Review, 'revision'>[]
}
type QueueCase = {
  code: string; version: string; name: string; closes_at: string | null
  decision: Decision | null; newer_saved: boolean; profile_changed: boolean; tasks: Task[]
}
const decisionLabels = { go: 'Tham gia', no_go: 'Không tham gia', review: 'Cần bổ sung' }
const requirementLabels = {
  missing_source: 'Chưa có căn cứ', review: 'Cần xác minh', below: 'Không đạt ngưỡng',
  value_met: 'Đạt ngưỡng số · cần xác minh', missing_profile: 'Thiếu minh chứng', not_required: 'Không yêu cầu · cần xác minh',
  declared: 'Đạt theo số tự khai · thiếu minh chứng',
}
const shortDay = (day: string) => day.split('-').reverse().join('/')
const reviewTime = (stamp: string) => formatTime(stamp.includes('+') ? stamp : stamp.replace(' ', 'T') + 'Z')
const caseApi = (code: string, version: string) =>
  'bid-workspace/' + [code, version].map(encodeURIComponent).join('/')

export function Pending({ error, retry }: { error?: string; retry: () => void }) {
  return error ? <div className="failure" role="alert">{error} <Button variant="outline" onClick={retry}>Thử lại</Button></div>
    : <p className="panel empty" role="status">Đang tải…</p>
}

type QueueFilter = 'all' | 'overdue' | 'review'
function queueFilter(): QueueFilter {
  const value = new URLSearchParams(location.search).get('viec')
  return value === 'overdue' || value === 'review' ? value : 'all'
}

function queueQuery(filter: QueueFilter) {
  return filter === 'all' ? '' : '?viec=' + filter
}

const filterLabel = { all: 'Việc đang mở', overdue: 'Việc quá hạn', review: 'Gói cần rà hoặc duyệt' }

export function BidQueue() {
  const result = useBidData<{ items: QueueCase[]; today: string }>('bid-workspace/cases')
  const [filter, setFilter] = useState(queueFilter)
  function selectFilter(value: QueueFilter) {
    setFilter(value)
    history.replaceState(null, '', '/du-thau' + queueQuery(value))
  }
  const cases = result.data?.items ?? []
  const today = result.data?.today ?? ''
  const work = cases.flatMap(item => item.tasks.filter(task => !task.done).map(task => ({ item, task })))
    .sort((a, b) => (a.task.due_on ?? '9999').localeCompare(b.task.due_on ?? '9999'))
  const overdue = work.filter(({ task }) => task.due_on && task.due_on < today)
  const needsReview = (item: QueueCase) => !item.decision || item.decision === 'review' || item.newer_saved || item.profile_changed
  const deadline = (item: QueueCase) => item.closes_at ? noticeTime(item.closes_at) : Number.NaN
  const now = Date.now()
  const priority = (item: QueueCase) => deadline(item) >= now ? deadline(item) : Infinity
  const orderedCases = [...cases].sort((a, b) => priority(a) - priority(b))
  const waiting = orderedCases.filter(needsReview)
  const visibleWaiting = filter === 'review' || (filter === 'all' && !work.length && waiting.length > 0)
  const otherCases = visibleWaiting ? orderedCases.filter(item => !needsReview(item)) : orderedCases
  const visible = filter === 'overdue' ? overdue : work
  return <div className="bid-split-layout page-density bid-queue-page">
    <div className="bid-queue-main">
      <section className="panel" aria-label="Hàng đợi của đội">
        <div className="bid-section-heading"><div className="panel-heading"><h2>Hàng đợi của đội</h2>
          {result.data && <p>{cases.length} hồ sơ đang theo dõi · Ngày {shortDay(today)}</p>}</div>
          <div className="records-actions">
            <Button asChild variant="outline"><a href="/theo-doi">Theo dõi thay đổi</a></Button>
            <Button asChild><a href="/du-thau/danh-muc">Danh mục dự kiến</a></Button>
          </div>
        </div>
        {!result.data ? <Pending {...result} /> : <>
          <div className="bid-view-switch" aria-label="Lọc hàng đợi">
            {(['all', 'overdue', 'review'] as const).map((key, index) => <Button type="button" size="sm"
              key={key} variant={filter === key ? 'default' : 'outline'} aria-pressed={filter === key} onClick={() => selectFilter(key)}>
              {filterLabel[key]} · {[work.length, overdue.length, waiting.length][index]}
            </Button>)}
          </div>
          {visibleWaiting ? <>
            {filter !== 'review' && <h3 className="bid-subhead">Gói cần rà hoặc duyệt</h3>}
            <CaseList filter={filter} cases={waiting} empty="Hiện chưa có gói cần rà hoặc duyệt." continueLabel />
          </>
            : visible.length ? <div className="table-wrap opportunity-table"><table>
              <thead><tr><th>Việc tiếp theo</th><th>Người phụ trách</th><th>Hạn nội bộ</th></tr></thead>
              <tbody>{visible.map(({ item, task }) => <tr key={caseUrl(item.code, item.version) + task.requirement}>
                <th scope="row"><a className="row-link" href={caseUrl(item.code, item.version) + queueQuery(filter) + '#' + task.requirement}>
                  {requirementNames[task.requirement]}</a><small>{item.code} · {item.name}</small></th>
                <td><span className="mobile-data-label" aria-hidden="true">Người phụ trách</span>{task.owner || 'Chưa phân công'}</td>
                <td><span className="mobile-data-label" aria-hidden="true">Hạn nội bộ</span>{task.due_on ? shortDay(task.due_on) : 'Chưa đặt'}
                  {task.due_on && task.due_on < today && <small className="bid-overdue">Quá hạn</small>}</td>
              </tr>)}</tbody>
            </table></div> : <p className="empty">{filter === 'overdue' ? 'Hiện chưa có việc quá hạn.' : 'Hiện chưa có việc đang mở.'}</p>}
        </>}
      </section>
      {result.data && (!visibleWaiting || otherCases.length > 0) && <section className="panel">
        <div className="panel-heading"><h2>{visibleWaiting ? 'Gói đang xử lý khác' : 'Gói đang xử lý'}</h2></div>
        <CaseList filter={filter} cases={otherCases} empty="Gói đưa vào rà soát từ Cơ hội sẽ xuất hiện ở đây." />
        {!cases.length && <div className="actions bid-action-row"><Button asChild><a href="/co-hoi">Tìm gói ở Cơ hội</a></Button></div>}
      </section>}
    </div>
    <OpportunityScreening cases={cases} queueReady={Boolean(result.data)} />
  </div>
}

type ScreeningNotice = {
  code: string; version: string; name: string; closes_at: string | null; fit_reasons?: string[]
}

function OpportunityScreening({ cases, queueReady }: { cases: QueueCase[]; queueReady: boolean }) {
  const profile = useBidData<Profile>('bid-workspace/profile')
  const focus = profile.data?.focus.trim()
  const search = '/co-hoi?open=true&documents=text' + (focus ? '&sort=fit' : '')
  const catalog = useBidData<{ items: ScreeningNotice[] }>(focus && queueReady
    ? 'procurement/notices?saved_only=true&open_only=true&documents=text&sort=fit&limit=10' : null)
  const shortlist = catalog.data?.items.filter(item => item.fit_reasons?.length
    && !cases.some(entry => entry.code === item.code)).slice(0, 5)
  return <section className="panel bid-screening" aria-labelledby="bid-screening-title">
    <header className="panel-heading">
      <h2 id="bid-screening-title">Sàng lọc cơ hội</h2>
      <p>Tra gói còn hạn có trích đoạn E-HSMT.</p>
    </header>
    {profile.data ? <>
      {focus ? <dl><dt>Lĩnh vực quan tâm</dt><dd>{focus}</dd></dl>
        : <p>Thêm lĩnh vực quan tâm để ưu tiên gói khớp tên hoặc lĩnh vực.</p>}
      {focus && queueReady && (shortlist ? shortlist.length ? <>
        <p>Khớp tên hoặc lĩnh vực trong 10 kết quả đầu. Mở E-HSMT để kiểm điều kiện.</p>
        <ul className="bid-case-list">{shortlist.map(item => <li key={item.code}>
          <div>
            <a className="row-link" href={noticeUrl(item.code, item.version) + '?open=true&documents=text&sort=fit#tai-lieu'}>{item.name}</a>
            <small>{item.code} · Bản {item.version}{item.closes_at && ' · ' + formatTime(item.closes_at)}</small>
            <small>{item.fit_reasons?.join(' · ')}</small>
          </div>
        </li>)}</ul>
      </> : <p>Chưa thấy gói mới khớp trong nhóm kết quả đầu.</p>
        : <Pending error={catalog.error} retry={catalog.retry} />)}
    </> : <Pending error={profile.error ? 'Chưa tải được hồ sơ năng lực.' : undefined} retry={profile.retry} />}
    <div className="actions bid-action-row">
      <Button asChild><a href={search}>{focus ? 'Xem gói theo mức khớp' : 'Xem gói có trích đoạn'}</a></Button>
      <Button asChild variant="outline"><a href="/nang-luc">Hồ sơ năng lực</a></Button>
    </div>
  </section>
}

function CaseList({ cases, empty, filter, continueLabel = false }: { cases: QueueCase[]; empty: string; filter: QueueFilter; continueLabel?: boolean }) {
  return cases.length ? <ul className="bid-case-list">{cases.map(item => <li key={caseUrl(item.code, item.version)}>
    <div><a href={caseUrl(item.code, item.version) + queueQuery(filter)} className="row-link">{item.name}{continueLabel && <span aria-hidden="true"> · Tiếp tục rà</span>}</a>
      <small>{item.code} · Bản lưu {item.version}{item.closes_at && ' · ' + formatTime(item.closes_at)}</small></div>
    <span>{item.newer_saved || item.profile_changed ? 'Cần rà lại' : item.decision ? decisionLabels[item.decision] : 'Chờ duyệt'}</span>
  </li>)}</ul> : <p className="empty">{empty}</p>
}

export function BidCase({ code, version }: { code: string; version: string }) {
  const root = caseApi(code, version)
  const result = useBidData<Analysis>(root + '/analysis' + savedQuery)
  const [selected, setSelected] = useState(() => location.hash.slice(1) as RequirementKey)
  const data = result.data
  const firstBlocker = data?.requirements.find(item => item.state === 'below')
    ?? data?.requirements.find(item => !item.confirmation)
  const row = data?.requirements.find(item => item.key === selected) ?? firstBlocker ?? data?.requirements[0]
  const needsProof = row?.state === 'missing_profile' || row?.state === 'declared'
  useEffect(() => {
    const syncHash = () => setSelected(location.hash.slice(1) as RequirementKey)
    window.addEventListener('hashchange', syncHash)
    return () => window.removeEventListener('hashchange', syncHash)
  }, [])
  useEffect(() => {
    if (row?.key && location.hash === '#' + row.key) {
      const button = document.getElementById('requirement-' + row.key)
      button?.focus({ preventScroll: true })
      button?.scrollIntoView({ block: 'nearest' })
    }
  }, [row?.key])
  function select(key: RequirementKey) {
    history.replaceState(null, '', '#' + key)
    setSelected(key)
  }

  return <div className="page-density bid-case-page">
    <Button asChild variant="ghost"><a href={'/du-thau' + queueQuery(queueFilter())}>
      <ArrowLeft size={16} aria-hidden="true" /> Về hàng đợi</a></Button>
    {!data || !row ? <Pending {...result} /> : <>
      <section className="panel bid-analysis">
        <header className="panel-heading"><small>{code} · Bản lưu {version}{data.closes_at && ' · Hạn ' + formatTime(data.closes_at)}</small>
          <h2>{data.name}</h2>
          <a className="row-link" href={noticeUrl(code, version) + '#tai-lieu'}>Mở hồ sơ thông báo</a>
        </header>
        <div className="bid-outcome" data-state={data.suggestion}>
          <strong>{data.suggestion === 'no_go' ? 'Đề xuất No-Go · không đạt ngưỡng đã ghi nhận'
            : data.go_available ? 'Đã xác nhận các nhóm điều kiện đã rà' : 'Cần bổ sung hoặc xác minh điều kiện'}</strong>
          <span>{data.read_blocks} phần đã đọc · {data.eligibility === 'open' ? 'Còn hạn' : data.eligibility === 'closed' ? 'Đã đóng hoặc có kết quả' : 'Chưa xác định hạn'}</span>
          {data.newer_saved && <a className="row-link" href={noticeUrl(code, data.newer_saved)}>Xem bản lưu mới hơn {data.newer_saved}</a>}
        </div>
        {firstBlocker && <dl className="records-readout bid-review-summary">
          <div><dt>Điều kiện cần xem</dt><dd>{firstBlocker.label}</dd>
            {firstBlocker.minimum != null && <small title={formatPrice(firstBlocker.minimum, 'VND')}>Yêu cầu {formatCompactVnd(firstBlocker.minimum, 'VND', 3)}</small>}</div>
          <div><dt>Trạng thái minh chứng</dt><dd>{requirementLabels[firstBlocker.state]}</dd></div>
          <div><dt>Tiếp theo</dt><dd><a className="row-link" href={'#' + firstBlocker.key} onClick={() => {
            select(firstBlocker.key)
            const condition = document.getElementById('requirement-' + firstBlocker.key)
            condition?.focus({ preventScroll: true })
            condition?.scrollIntoView({ block: 'nearest' })
          }}>Mở căn cứ và checklist</a></dd></div>
        </dl>}
        {data.notes.length > 0 && <details className="bid-reading-notes"><summary>Ghi chú khi đọc ({data.notes.length})</summary>
          <ul className="bid-notes">{data.notes.map(note => <li key={note}>{note}</li>)}</ul></details>}
        <div className="bid-compare">
          <div>
            <h3 className="bid-subhead">Điều kiện</h3>
            <ul className="bid-requirements">{data.requirements.map(item => <li key={item.key}>
              <button type="button" id={'requirement-' + item.key} aria-pressed={item.key === row.key} onClick={() => select(item.key)}>
                <strong>{item.label}</strong><span data-state={item.confirmation ? 'confirmed' : item.state}>
                  {item.confirmation ? 'Đã xác nhận' : requirementLabels[item.state]}</span>
              </button></li>)}</ul>
          </div>
          <section className="bid-evidence" aria-label="Căn cứ của điều kiện">
            <h3 className="bid-subhead">{row.label}</h3>
            {row.minimum !== null && <p>Ngưỡng <strong>{formatPrice(row.minimum, 'VND')}</strong>
              {row.provided !== null && <> · {row.provided_by === 'proof' ? 'Theo minh chứng' : 'Đã khai'} <strong>{formatPrice(row.provided, 'VND')}</strong></>}</p>}
            {needsProof && <p><a className="row-link" href={'/nang-luc#' + (row.key === 'security' ? 'documents' : row.key)}>Bổ sung trong Hồ sơ năng lực</a></p>}
            {row.sources.length ? row.sources.map((source, index) =>
              <blockquote className="bid-source" key={index}><p>{source.quote}</p>
                <footer><a className="row-link" href={source.link} target="_blank" rel="noreferrer">
                  {source.label} · {source.location}{source.location === 'Webform' && source.page ? ' · ' + source.page : ''}
                  {' '}<ExternalLink size={12} aria-hidden="true" />
                </a></footer>
              </blockquote>) : <p className="empty">Chưa đọc được căn cứ cho điều kiện này từ bản lưu.</p>}
            <TeamProof row={row} />
            <a className="row-link bid-checklist-link" href="#checklist" onClick={event => {
              event.preventDefault()
              const checklist = document.getElementById('checklist')
              checklist?.focus({ preventScroll: true })
              checklist?.scrollIntoView()
            }}>Mở checklist cho điều kiện này</a>
            {!row.conflict && row.sources.length > 0 && row.state !== 'below' && !needsProof &&
              <ConfirmRequirement key={row.key + data.fingerprint} root={root} row={row}
                fingerprint={data.base_fingerprint} reload={result.refresh} />}
          </section>
        </div>
      </section>
      <section className="panel">
        <ReviewForm key={data.fingerprint} data={data} root={root} onSave={result.refresh} />
        {data.review_history && data.review_history.length > 0 && <details className="bid-reading-notes bid-action-row">
          <summary className="row-link">Lịch sử quyết định ({data.review_history.length})</summary>
          <ul className="bid-case-list">{data.review_history.map(item => <li key={item.updated_at}>
            <div><strong>{decisionLabels[item.decision]}</strong>
              <small>{item.reviewer} · {reviewTime(item.updated_at)}</small><p>{item.note}</p></div>
          </li>)}</ul>
        </details>}
      </section>
      <section className="panel" id="checklist" tabIndex={-1}>
        <div className="panel-heading"><h2>Checklist</h2><p>{data.tasks.filter(task => !task.done).length} việc đang mở</p></div>
        <TaskForm key={row.key + (data.tasks.find(task => task.requirement === row.key)?.revision ?? 0)} root={root} row={row}
          initial={data.tasks.find(task => task.requirement === row.key)} reload={result.refresh} />
        {data.tasks.length > 0 && <ul className="bid-case-list">{data.tasks.map(task => <li key={task.requirement}>
          <div><button type="button" className="row-link" onClick={() => select(task.requirement)}>{requirementNames[task.requirement]}</button>
            <small>{task.owner || 'Chưa phân công'}{task.due_on ? ' · ' + shortDay(task.due_on) : ''}</small></div>
          <span>{task.done ? 'Hoàn tất' : 'Đang mở'}</span>
        </li>)}</ul>}
      </section>
    </>}
  </div>
}

function TeamProof({ row }: { row: Requirement }) {
  if (!row.gap && !row.proofs.length) return null
  return <>
    <h4 className="bid-subhead">Minh chứng của đội</h4>
    {row.gap && <p>{row.gap}</p>}
    <ul className="bid-case-list">{row.proofs.map(proof => <li key={proof.id}>
      <div>{proof.link ? <a className="row-link" href={proof.link} target="_blank" rel="noreferrer">{proof.title}</a> : <strong>{proof.title}</strong>}
        <small>{[proof.holder, proof.value_vnd !== null && formatPrice(proof.value_vnd, 'VND')].filter(Boolean).join(' · ')}</small></div>
      <span>{!proof.usable && 'Không tính: '}{proof.reason}</span>
    </li>)}</ul>
  </>
}

function ConfirmRequirement({ root, row, fingerprint, reload }: {
  root: string; row: Requirement; fingerprint: string; reload: () => void
}) {
  const [note, setNote] = useState(row.confirmation)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      await api(root + '/requirements/' + row.key, jsonRequest('PUT', { note, fingerprint, previous: row.confirmation }))
      reload()
    } catch (failure) { setError((failure as Error).message) }
    finally { setSaving(false) }
  }
  return <form className="bid-review" onSubmit={submit}>
    <label className="filter-field">Minh chứng đã đối chiếu<Input value={note} onChange={event => setNote(event.target.value)}
      placeholder="Tên, kỳ, phạm vi hoặc số chứng từ" required maxLength={1000} /></label>
    <div className="actions"><Button type="submit" size="sm" variant="outline" disabled={saving || !note.trim()}>
      {row.confirmation ? 'Cập nhật xác nhận' : 'Xác nhận đáp ứng'}</Button></div>
    {error && <p className="failure" role="alert">{error}</p>}
  </form>
}

function ReviewForm({ data, root, onSave }: { data: Analysis; root: string; onSave: () => void }) {
  const [review, setReview] = useState(data.review)
  const [decision, setDecision] = useState<Decision>(data.stale ? 'review' : review?.decision ?? data.suggestion)
  const [note, setNote] = useState(data.stale ? '' : review?.note ?? '')
  const [versionConfirmed, setVersionConfirmed] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState('')
  const canSave = !!note.trim() && (decision !== 'go' || (data.go_available && versionConfirmed))
  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setSaved(false)
    setError('')
    try {
      setReview(await api<Review>(root + '/review' + savedQuery, jsonRequest('PUT', {
        fingerprint: data.fingerprint, revision: review?.revision ?? '', decision, note, version_confirmed: versionConfirmed,
      })))
      setSaved(true)
      onSave()
    } catch (failure) { setError((failure as Error).message) }
    finally { setSaving(false) }
  }
  return <form className="bid-review bid-decision" onSubmit={submit}>
    <h2 className="bid-subhead">Quyết định của đội</h2>
    {review && <p className="empty">Lần lưu gần nhất · {decisionLabels[review.decision]} · {review.reviewer}
      {' · '}{reviewTime(review.updated_at)}</p>}
    {data.stale && !saved && review && <p className="empty bid-overdue">Căn cứ đã đổi. Lý do đã lưu: {review.note}</p>}
    <label className="filter-field">Quyết định<select aria-label="Quyết định" value={decision}
      onChange={event => { setDecision(event.target.value as Decision); setSaved(false) }}>
      {(['review', 'go', 'no_go'] as const).map(key => <option key={key} value={key} disabled={key === 'go' && !data.go_available}>
        {decisionLabels[key]}</option>)}</select></label>
    {!data.go_available && <p className="empty">Cần xác minh các điều kiện và tình trạng gói trước khi xác nhận tham gia.</p>}
    {decision === 'go' && <label className="bid-check"><input type="checkbox" checked={versionConfirmed}
      onChange={event => setVersionConfirmed(event.target.checked)} /> Đã đối chiếu bản đang hiệu lực và đủ các điều kiện bắt buộc.</label>}
    <label className="filter-field">Căn cứ quyết định<textarea value={note} onChange={event => { setNote(event.target.value); setSaved(false) }}
      required maxLength={4000} rows={3} /></label>
    <div className="actions"><Button type="submit" disabled={saving || !canSave}>Lưu quyết định</Button>
      {saved && <span role="status">Đã lưu · {decisionLabels[decision]}</span>}</div>
    {error && <p className="failure" role="alert">{error}</p>}
  </form>
}

function TaskForm({ root, row, initial, reload }: { root: string; row: Requirement; initial?: Task; reload: () => void }) {
  const [owner, setOwner] = useState(initial?.owner ?? '')
  const [dueOn, setDueOn] = useState(initial?.due_on ?? '')
  const [done, setDone] = useState(Boolean(initial?.done))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      await api(root + '/tasks/' + row.key, jsonRequest('PUT', { owner, due_on: dueOn || null, done, revision: initial?.revision ?? 0 }))
      reload()
    } catch (failure) { setError((failure as Error).message) }
    finally { setSaving(false) }
  }
  return <form className="bid-task" onSubmit={submit}>
    <h3 className="bid-subhead">{initial ? 'Cập nhật việc' : 'Tạo việc'} · {row.label}</h3>
    <div className="filters">
      <label className="filter-field">Người phụ trách<Input value={owner} maxLength={100} onChange={event => setOwner(event.target.value)} /></label>
      <label className="filter-field">Hạn nội bộ<Input type="date" value={dueOn} onChange={event => setDueOn(event.target.value)} /></label>
      {initial && <label className="bid-check"><input type="checkbox" checked={done} onChange={event => setDone(event.target.checked)} /> Hoàn tất</label>}
      <Button type="submit" disabled={saving}>{initial ? 'Lưu việc' : 'Tạo việc'}</Button>
    </div>
    {error && <p className="failure" role="alert">{error}</p>}
  </form>
}
