import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { SectorScope, readScope } from './SectorScope'
import { api } from './api'
import { jsonRequest } from './bidApi'

type State = 'pass' | 'unknown' | 'fail'
type Check = {
  state: State; observed: number | boolean | null
  rule: { key: string; reason: string; simulated: boolean; clause: { label?: string; amount?: number; unit?: string } }
}
type Item = {
  code: string; lines: number; version: string; title: string; sector: string; province: string; closes: string
  hours: number; capital: number; budget: number; original: State; reason: string; blocked_if_added?: string[]
  hard: { state: State; children: Check[] }
  score: { coverage: number; points: number | null; criteria: Record<string, { contribution: number | null }> }
}
type Plan = {
  ids: string[]; total: number; value: number; ms: number
  usage: Record<string, { used: number; limit: number }>
}
type Result = {
  batch: { as_of: string }; total: number; opened: number; candidates: number; eligible: number
  profile: { id: string; revision: number; sector: string; province: string; hours: number; capital: number }
  sectors: string[]; dates: string[]; calendar: Record<string, number>; items: Record<string, Item>
  scenario: { scope: string; sectors: string[]; objective: 'score' | 'count' | 'value'; assume: boolean; sector: number; province: number; hours: number | null }
  status: 'empty' | 'optimal' | 'incomplete' | 'unavailable' | 'solver_error'
  greedy: Plan; milp: Plan | null
}
const number = (n: number) => n.toLocaleString('vi-VN')
const money = (n: number) => number(n) + ' đ'
const names = { pass: 'Đạt', fail: 'Không đạt', unknown: 'Cần xác minh' }
const labels: Record<string, string> = { sector: 'Ngành', province: 'Địa bàn', capital: 'vốn', hours: 'giờ' }
const request = (body: object) => api<Result>('r2/portfolio/bidtwin', jsonRequest('POST', body))
const chosen = (r: Result) => r.status === 'optimal' && r.milp ? r.milp : r.greedy
const codes = (ids: string[]) => ids.map(id => id.split('/')[1]).join(', ') || '—'

function reason(item: Item, result: Result) {
  if (item.reason === 'selected') return result.status === 'optimal' ? 'Chọn trong tổ hợp tối ưu' : 'Chọn theo thứ tự Greedy'
  if (item.reason === 'excluded') {
    const limits = item.blocked_if_added ?? []
    const first = limits.find(k => !labels[k])
    return limits.length ? 'Thêm sẽ vượt ' + [...limits.filter(k => labels[k]).map(k => labels[k]),
      ...(first ? ['giờ đến ' + first] : [])].join(', ') : 'Xếp sau khi bằng điểm mục tiêu'
  }
  if (item.reason === 'insufficient_coverage') return 'Chưa đủ dữ liệu tính điểm'
  if (item.reason === 'missing_input') return 'Thiếu dữ liệu nguồn lực hoặc giá trị'
  return item.hard.children.filter(c => c.state !== 'pass').map(c => c.rule.key).join(', ')
}

function Evidence({ item }: { item: Item }) {
  return <details>
    <summary className="row-link">Xem căn cứ</summary>
    <p>{item.title} · {item.province} · {item.lines} dòng</p>
    {item.hard.children.map(({ state, rule, observed }) => <p key={rule.key}>
      <strong>{rule.key} · {names[state]}</strong> · {rule.clause.label}
      {rule.clause.amount != null && ' ≥ ' + number(rule.clause.amount) + ' ' + rule.clause.unit}
      <small>{rule.reason}{typeof observed === 'number' && ' · ' + number(observed)}</small>
    </p>)}
    <p>Đóng góp điểm {Object.entries(item.score.criteria).map(([key, c]) =>
      labels[key] + ' ' + (c.contribution == null ? 'chưa rõ' : number(c.contribution * 100))).join(' · ')}</p>
  </details>
}

function Comparison({ result, previous }: { result: Result; previous?: Result }) {
  const { milp, greedy, scenario, status } = result
  const best = chosen(result)
  const before = previous && chosen(previous)
  const union = new Set([...best.ids, ...(before?.ids ?? [])])
  const common = best.ids.filter(id => before?.ids.includes(id)).length
  const objectives = { value: 'Giá trị cơ hội', count: 'Số gói', score: 'Tổng điểm' }
  const checks = Object.values(result.items).flatMap(item => item.hard.children)
  const verified = checks.filter(c => !c.rule.simulated && c.state !== 'unknown').length
  const objective = (n: number) => scenario.objective === 'score' ? number(n / 100) + ' điểm'
    : scenario.objective === 'value' ? money(n) : n + ' gói'
  const rows: [string, (p: Plan) => string][] = [
    ['Mục tiêu', p => objective(p.total)], ['Số gói', p => String(p.ids.length)],
    ['Giá trị cơ hội', p => money(p.value)],
    ['Giờ theo lịch', p => p.usage.hours.used + ' / ' + p.usage.hours.limit],
    ['Vốn', p => money(p.usage.capital.used) + ' / ' + money(p.usage.capital.limit)],
    ['Thời gian', p => number(p.ms) + ' ms'], ['Mã gói', p => codes(p.ids)],
  ]
  return <section className="panel">
    <header className="panel-heading" role="status">
      <h2>{best.ids.length ? 'Đề xuất ' + best.ids.length + ' gói' : 'Danh mục rỗng'}</h2>
      <p>{result.total} gói · {result.opened} đang mở · {result.candidates} ứng viên · {result.eligible} đủ điều kiện</p>
      <p>{verified}/{checks.length} điều kiện có kết luận từ hồ sơ gốc · {checks.filter(c => c.rule.simulated).length} điều kiện dùng giả định</p>
      <p>{scenario.assume ? 'Mô phỏng có giả định' : 'Chỉ dùng căn cứ đã xác minh'} · Quyết định tham gia thuộc về đội.</p>
    </header>
    {status === 'empty' ? <p>Không có gói đủ điều kiện để chạy solver. Xem từng căn cứ bên dưới.</p> : <>
      {status !== 'optimal' && <p role="alert">Dùng Greedy vì {status === 'incomplete' ? 'MILP chưa hoàn tất' : 'không chạy được CBC'}. Chưa chứng minh tối ưu.</p>}
      {!best.ids.length && <p>Không chọn được gói với giới hạn và mục tiêu hiện tại.</p>}
      <div className="table-wrap"><table>
        <thead><tr><th>So phương án</th><th>MILP {status === 'incomplete' && '(chưa hoàn tất)'}</th><th>Greedy</th></tr></thead>
        <tbody>{rows.map(([title, render]) => <tr key={title}><th>{title}</th><td>{milp ? render(milp) : '—'}</td><td>{render(greedy)}</td></tr>)}</tbody>
      </table></div>
    </>}
    {before && previous && <div className="bid-outcome"><strong>So với lần chạy trước</strong>
      <small>{previous.scenario.scope === 'profile' ? previous.profile.sector : previous.scenario.sectors.join(', ') || 'Tất cả ngành'} · {objectives[previous.scenario.objective]} · trọng số {previous.scenario.sector}/{previous.scenario.province} · {before.usage.hours.limit} giờ · {money(before.usage.capital.limit)} · {previous.scenario.assume ? 'có giả định' : 'đã xác minh'}</small>
      <p>Thêm {codes(best.ids.filter(id => !before.ids.includes(id)))} · Bớt {codes(before.ids.filter(id => !best.ids.includes(id)))}</p>
      <p>Giữ chung {common}/{union.size} gói trong hai danh mục · {result.dates.filter(d => result.calendar[d] !== previous.calendar[d]).length} ngày thay đổi giờ</p>
      <p>Chênh lệch giá trị cơ hội {money(best.value - before.value)}</p>
    </div>}
  </section>
}

export function SharedPortfolio() {
  const [result, setResult] = useState<Result>()
  const [previous, setPrevious] = useState<Result>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(true)
  const [dirty, setDirty] = useState(false)
  const [manual, setManual] = useState(false)
  const [attempt, retry] = useState(0)
  useEffect(() => {
    let active = true
    setBusy(true)
    setError('')
    request({}).then(r => { if (active) setResult(r) }, e => { if (active) setError(e.message) })
      .finally(() => { if (active) setBusy(false) })
    return () => { active = false }
  }, [attempt])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!result) return
    const form = new FormData(event.currentTarget)
    const read = (name: string) => Number(form.get(name))
    if (!read('sector') && !read('province')) return setError('Tổng trọng số phải dương.')
    const calendar = manual ? Object.fromEntries(result.dates.map(day => [day, read(day)])) : null
    setError('')
    setBusy(true)
    try {
      const next = await request({ ...readScope(form), hours: read('hours'), capital: read('capital'), objective: form.get('objective'),
        sector: read('sector'), province: read('province'), assume: form.has('assume'), calendar })
      setPrevious(result)
      setResult(next)
      setDirty(false)
    } catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }

  if (!result) return busy ? <p role="status">Đang đọc dữ liệu…</p>
    : <section className="panel"><p role="alert">{error}</p><Button onClick={() => retry(attempt + 1)}>Thử lại</Button></section>
  const { profile, dates } = result
  const field = (name: string, label: string, initial: number, max: number) =>
    <label className="filter-field" key={name}>{label}<Input type="number" min={0} max={max} required name={name} defaultValue={initial} /></label>
  return <div className="page-density twin">
    <section className="panel">
      <header className="panel-heading"><h2>Danh mục dự kiến · Mô phỏng</h2>
        <p>Dữ liệu tổng hợp ngày {result.batch.as_of} · {profile.id} bản {profile.revision} · {profile.sector} · {profile.province}</p>
      </header>
      <form onSubmit={submit} onChange={() => { setDirty(true); setError('') }}>
        <fieldset disabled={busy}>
          <SectorScope sectors={result.sectors} focus={profile.sector} />
          <div className="filters">
            {field('capital', 'Vốn (VND)', profile.capital, 1e15)}
            {field('hours', 'Giới hạn giờ', profile.hours, 100000)}
            <label className="filter-field">Tối đa hóa<select name="objective">
              <option value="value">Giá trị cơ hội</option><option value="score">Tổng điểm</option><option value="count">Số gói</option>
            </select></label>
            {field('sector', 'Trọng số ngành', 60, 100)}
            {field('province', 'Trọng số địa bàn', 40, 100)}
          </div>
          <small>Trùng ngành hoặc địa bàn được trọn điểm tiêu chí đó. Trọng số 60/40 là ví dụ, chỉ ảnh hưởng lựa chọn theo tổng điểm.</small>
          <details><summary className="row-link">Lịch chuẩn bị · {dates[0]} đến {dates.at(-1)}</summary>
            <small>Mặc định chia đều cả cuối tuần, giờ dư vào ngày đầu kỳ. Hoàn tất trước ngày đóng thầu.</small>
            <label><input type="checkbox" checked={manual} onChange={e => setManual(e.target.checked)} /> Nhập giờ từng ngày</label>
            <div className="twin-days">{dates.map(d => manual ? field(d, d, result.calendar[d] ?? 0, 100000)
              : <small key={d}>{d} · {dirty ? 'chờ chạy lại' : result.calendar[d] + ' giờ'}</small>)}</div>
          </details>
          <label><input name="assume" type="checkbox" /> <strong>Mô phỏng có giả định</strong> · Xác nhận HD01 khi thiếu nhãn, đáp ứng BOQ và bảo lãnh đúng hạn yêu cầu. Giữ các gói đang chờ HD01 để rà soát.</label>
          <div className="actions"><Button type="submit">Chạy BidTwin</Button>
            {busy ? <span role="status">Đang tính…</span> : dirty && <small>Chạy lại để cập nhật kết quả.</small>}</div>
        </fieldset>
        {error && <p className="failure" role="alert">{error}</p>}
      </form>
    </section>
    {!busy && !dirty && !error && <>
      <Comparison result={result} previous={previous} />
      <section className="panel">
        <header className="panel-heading"><h2>Đối chiếu từng gói</h2>
          <p>Điểm trên 100 · Độ phủ theo trọng số có dữ liệu · Mở căn cứ để xem điều khoản bắt buộc.</p></header>
        <div className="table-wrap"><table>
          <thead><tr><th>Gói / bản · hạn</th><th>Giá gói · nhu cầu</th><th>Điều kiện</th><th>Điểm · độ phủ</th><th>Kết quả</th></tr></thead>
          <tbody>{Object.entries(result.items).map(([key, item]) => <tr key={key}>
            <th scope="row">{item.code}/{item.version ?? '?'}<small>{item.closes} · {item.sector}</small></th>
            <td>{money(item.budget)}<small>{item.hours} giờ · {money(item.capital)}</small></td>
            <td>{names[item.hard.state]}{result.scenario.assume && <small>Gốc · {names[item.original]}</small>}</td>
            <td>{item.score.points == null ? '—' : number(item.score.points / 100)} · {number(item.score.coverage * 100)}%</td>
            <td>{reason(item, result)}<Evidence item={item} /></td>
          </tr>)}</tbody>
        </table></div>
      </section>
    </>}
  </div>
}
