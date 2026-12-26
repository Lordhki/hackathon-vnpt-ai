import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from './api'
import { jsonRequest } from './bidApi'
import { caseUrl } from './routes'
import { readScope, SectorScope } from './SectorScope'

const states = { pass: 'Đạt', fail: 'Không đạt', unknown: 'Cần xác minh', not_required: 'Không áp dụng' }
type Check = {
  key: string; label: string; state: keyof typeof states; reason: string; confirmation: string
  minimum: number | null; provided: number | null; provided_by: string | null
  need: { years?: number[]; stated?: boolean; since?: number } | null
  sources: { quote: string; link: string }[]
  proofs: { id: number; title: string; revision: number; usable: boolean; reason: string; link?: string
    year?: number; accepted_on?: string; valid_until?: string; value_vnd: number | null }[]
}
type Item = {
  source: string; code: string; version: string; title: string; sector: string; closes: string | null
  budget: number | null; state: keyof typeof states; block: string | null; checks: Check[]; notes: string[]
  reason: string; blocked?: string[]
}
type Result = {
  profile: { name: string; focus: string; revision: string }; sectors: string[]; today: string
  total: number; opened: number; eligible: number; stale: boolean; items: Record<string, Item>
  status: string; plan: null | { objective: 'value' | 'count'; total: number; ids: string[]; usage: Record<string, { used: number; limit: number }> }
}
const request = (body: object) => api<Result>('r2/portfolio/workspace', jsonRequest('POST', body))
const money = (value: number) => value.toLocaleString('vi-VN') + ' đ'

function Conditions({ item }: { item: Item }) {
  return <details>
    <summary className="row-link">Điều kiện và minh chứng</summary>
    {item.checks.map(c => <section className="twin-check" key={c.key}>
      <strong>{c.label} · {states[c.state]}</strong>
      <small>{c.reason} {c.confirmation}</small>
      {c.need?.years?.length ? <p>Năm {c.need.stated ? 'yêu cầu' : 'tạm tính'} · {c.need.years.join(', ')}</p> : null}
      {c.need?.since && <p>Nghiệm thu từ năm {c.need.since}</p>}
      {c.minimum != null && <p>Ngưỡng {money(c.minimum)}{c.provided != null &&
        ' · ' + (c.provided_by === 'proof' ? 'Minh chứng ' : 'Tự khai ') + money(c.provided)}</p>}
      {c.sources.map((s, index) => <p key={index}><a className="row-link" href={s.link} target="_blank" rel="noreferrer">{s.quote}</a></p>)}
      {c.proofs.map(p => <p key={p.id}>
        <a className="row-link" href={p.link || undefined} target="_blank" rel="noreferrer">{p.title}</a> · bản {p.revision}
        {p.year && ' · ' + p.year}{p.accepted_on && ' · nghiệm thu ' + p.accepted_on}
        {p.valid_until && ' · hết hạn ' + p.valid_until}{p.value_vnd != null && ' · ' + money(p.value_vnd)}
        <small>{!p.usable && 'Không tính · '}{p.reason}</small>
      </p>)}
    </section>)}
    {item.notes.map(note => <small key={note}>{note}</small>)}
  </details>
}

function resources(form: FormData, items: Record<string, Item>) {
  const calendar: Record<string, number> = {}
  const hours = form.getAll('available')
  form.getAll('day').forEach((value, i) => {
    const day = String(value)
    if (!day && !hours[i]) return
    if (!day || !hours[i] || day in calendar) throw new Error('Nhập đủ giờ và ngày, mỗi ngày một lần.')
    calendar[day] = Number(hours[i])
  })
  const estimates: Record<string, { hours: number; capital: number }> = {}
  for (const key of Object.keys(items)) {
    const work = form.get('hours-' + key)
    const cost = form.get('capital-' + key)
    if (!work && !cost) continue
    if (!work || !cost) throw new Error('Cần nhập cả giờ và vốn của gói ' + items[key].code)
    estimates[key] = { hours: Number(work), capital: Number(cost) }
  }
  return { calendar, estimates, capital: form.get('capital') ? Number(form.get('capital')) : null }
}

export function WorkspacePortfolio() {
  const [data, setData] = useState<Result>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(true)
  const [dirty, setDirty] = useState(false)
  const [days, setDays] = useState(1)
  useEffect(() => {
    let active = true
    request({}).then(r => { if (active) setData(r) }, e => { if (active) setError(e.message) })
      .finally(() => { if (active) setBusy(false) })
    return () => { active = false }
  }, [])
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setError('')
    setBusy(true)
    try {
      const result = await request({ ...readScope(form), ...resources(form, data?.items ?? {}), objective: form.get('objective') })
      setData(result)
      setDirty(false)
    } catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  const items = Object.entries(data?.items ?? {})
  const plan = data?.plan
  const current = !dirty && !busy && !error
  if (!data) return busy ? <p role="status">Đang kiểm tra hồ sơ đã lưu…</p>
    : <section className="panel"><p role="alert">{error}</p><Button onClick={() => location.reload()}>Tải lại</Button></section>
  return <form className="page-density twin" onSubmit={submit} onChange={() => { setDirty(true); setError('') }}>
    <section className="panel">
      <header className="panel-heading">
        <h2>Dữ liệu thật · Hồ sơ đã lưu</h2>
        <p>{data.today} · <a className="row-link" href="/nang-luc">{data.profile.name || 'Hồ sơ đội'}</a> · bản {data.profile.revision.slice(0, 10)}</p>
        <p>{data.total} mã có tài liệu · {data.opened} đang mở · Bản lưu trên máy có thể chậm hơn nguồn công bố.</p>
      </header>
      <fieldset disabled={busy}>
        <SectorScope sectors={data.sectors} focus={data.profile.focus} />
        <div className="filters">
          <label className="filter-field">Mục tiêu<select name="objective"><option value="value">Giá trị cơ hội</option><option value="count">Số gói</option></select></label>
          <label className="filter-field">Vốn đội (VND)<Input type="number" name="capital" min={0} max={1e15} /></label>
        </div>
        <details><summary className="row-link">Lịch giờ của đội</summary>
          <small>Chỉ tính những ngày đã nhập, từ hôm nay đến trước ngày đóng thầu.</small>
          {Array.from({ length: days }, (_, i) => <div className="filters" key={i}>
            <label className="filter-field">Ngày {i + 1}<Input name="day" type="date" min={data.today} /></label>
            <label className="filter-field">Giờ trống {i + 1}<Input name="available" type="number" min={0} max={100000} /></label>
          </div>)}
          <Button type="button" variant="outline" disabled={days >= 366} onClick={() => setDays(days + 1)}>Thêm ngày</Button>
        </details>
        <div className="actions"><Button type="submit">Đối chiếu và chạy BidTwin</Button>
          <small>{busy ? 'Đang đối chiếu…' : dirty ? 'Chạy lại để áp dụng thay đổi.' : 'Đội giữ quyết định cuối cùng.'}</small></div>
      </fieldset>
      {error && <p className="failure" role="alert">{error}</p>}
    </section>
    {current && <section className="panel" role="status">
      <h2>{plan?.ids.length ? 'Đề xuất ' + plan.ids.length + ' gói' : 'Danh mục rỗng'}</h2>
      <p>{items.length} gói trong phạm vi · {data.eligible} gói đủ căn cứ và nguồn lực đầu vào</p>
      {data.stale && <p>Phạm vi hoặc căn cứ đã đổi. Dự toán không khớp đã được bỏ qua.</p>}
      {!items.length && <p>Không có bản phù hợp. Kiểm tra ngành và hạn nộp.</p>}
      {plan && <p>{data.status === 'optimal' ? 'MILP' : 'Greedy dự phòng · chưa chứng minh tối ưu'} · {plan.usage.hours.used}/{plan.usage.hours.limit} giờ · {money(plan.usage.capital.used)} / {money(plan.usage.capital.limit)}</p>}
      {plan?.objective === 'value' && <p>Giá trị cơ hội {money(plan.total)}</p>}
      {plan?.ids.map(id => <strong key={id}>{data.items[id].code} </strong>)}
    </section>}
    {items.map(([key, item]) => <section className="panel" key={key}>
      <header className="panel-heading"><h2>{item.code}/{item.version} · {states[item.state]}</h2>
        <p>{item.title}</p><p>{item.source} · {item.sector} · Hạn {item.closes || 'chưa rõ'} · {item.budget == null ? 'Chưa rõ giá' : money(item.budget)}</p>
        {current && <p><strong>{item.reason}</strong> {item.blocked?.length ? '· Vượt ' + item.blocked.map(k => k === 'capital' ? 'vốn' : k === 'hours' ? 'giờ' : 'giờ đến ' + k).join(', ') : ''}</p>}
      </header>
      {item.state === 'pass' && !item.block && <fieldset disabled={busy}><div className="filters">
        <label className="filter-field">Giờ chuẩn bị gói<Input name={'hours-' + key} type="number" min={1} max={100000} /></label>
        <label className="filter-field">Vốn gói (VND)<Input name={'capital-' + key} type="number" min={0} max={1e15} /></label>
      </div></fieldset>}
      <Conditions item={item} />
      <p className="bid-action-row"><a className="row-link" href={caseUrl(item.code, item.version)}>Mở rà soát bản {item.version}</a></p>
    </section>)}
  </form>
}
