import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from './api'
import { jsonRequest, useBidData } from './bidApi'
import { Pending } from './BidWorkspace'

type EvidenceStatus = 'verified' | 'pending' | 'rejected'
type Scenario = {
  tenders: { id: string; name: string; evidence: string; hours: number; capital: number; value: number }[]
  evidence: { id: string; name: string; status: EvidenceStatus }[]
}
type Selection = { ids: string[]; hours: number; capital: number; value: number }
type Simulation = { optimal: Selection; baseline: Selection; reasons: Record<string, string> }
const money = (value: number) => new Intl.NumberFormat('vi-VN').format(value) + ' triệu đồng'
const names = { verified: 'Đủ minh chứng', pending: 'Cần xác minh', rejected: 'Không đáp ứng' }

export function BidPortfolio() {
  const data = useBidData<Scenario>('workspace')
  if (!data.data) return <Pending {...data} />
  return <SimulationForm initial={data.data} />
}

function SimulationForm({ initial }: { initial: Scenario }) {
  const [scenario, setScenario] = useState(initial)
  const [hours, setHours] = useState('280')
  const [capital, setCapital] = useState('2000')
  const [result, setResult] = useState<Simulation>()
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const run = (h: string, c: string) => api<Simulation>('portfolio', jsonRequest('POST', { hours: Number(h), capital: Number(c) }))
  useEffect(() => {
    let active = true
    run('280', '2000').then(value => { if (active) setResult(value) },
      failure => { if (active) setError(failure.message) }).finally(() => { if (active) setBusy(false) })
    return () => { active = false }
  }, [])
  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try { setResult(await run(hours, capital)) }
    catch (failure) { setError((failure as Error).message) }
    finally { setBusy(false) }
  }
  async function changeEvidence(id: string, status: EvidenceStatus) {
    setBusy(true)
    setError('')
    setResult(undefined)
    try {
      setScenario(await api<Scenario>('evidence/' + id, jsonRequest('PATCH', { status })))
      setResult(await run(hours, capital))
    } catch (failure) { setError((failure as Error).message) }
    finally { setBusy(false) }
  }

  return <>
    <section className="panel">
      <div className="panel-heading"><h2>Danh mục dự kiến</h2><p>Mô phỏng A–D · Giờ và vốn chuẩn bị dự thầu trong cùng kỳ.</p></div>
      <form className="filters" onSubmit={submit}>
        <label className="filter-field">Giờ khả dụng<Input required disabled={busy} min={0} max={10000} type="number" value={hours}
          onChange={event => { setHours(event.target.value); setResult(undefined) }} /></label>
        <label className="filter-field">Vốn (triệu đồng)<Input required disabled={busy} min={0} max={10000000} type="number" value={capital}
          onChange={event => { setCapital(event.target.value); setResult(undefined) }} /></label>
        <Button type="submit" disabled={busy}>Chạy mô phỏng</Button>
      </form>
      {error && <p className="failure" role="alert">{error}</p>}
      {result && <div className="bid-outcome" role="status">
        <strong>{result.optimal.ids.join(' + ') || 'Tập rỗng khả thi'}</strong>
        <span>{result.optimal.hours}/{hours} giờ · {money(result.optimal.capital)} / {money(Number(capital))}</span>
        <span>Tổng giá trị cơ hội {money(result.optimal.value)}</span>
      </div>}
      {busy && <p role="status">Đang tính danh mục…</p>}
      {result && <>
        <div className="table-wrap">
          <table>
            <caption className="sr-only">So phương án với cùng giới hạn giờ và vốn</caption>
            <thead><tr><th scope="col">Chỉ tiêu</th><th scope="col">Danh mục đề xuất</th><th scope="col">Ưu tiên gói giá trị lớn</th></tr></thead>
            <tbody>
              <tr><th scope="row">Gói được chọn</th><td>{result.optimal.ids.join(' + ') || 'Tập rỗng'}</td><td>{result.baseline.ids.join(' + ') || 'Tập rỗng'}</td></tr>
              <tr><th scope="row">Giờ sử dụng</th><td>{result.optimal.hours} giờ</td><td>{result.baseline.hours} giờ</td></tr>
              <tr><th scope="row">Vốn sử dụng</th><td>{money(result.optimal.capital)}</td><td>{money(result.baseline.capital)}</td></tr>
              <tr><th scope="row">Giá trị cơ hội</th><td>{money(result.optimal.value)}</td><td>{money(result.baseline.value)}</td></tr>
            </tbody>
          </table>
        </div>
        <p className="bid-action-row"><a className="row-link" href="/api/benchmark" target="_blank" rel="noreferrer">Mở kết quả benchmark đã lưu</a></p>
      </>}
    </section>
    <section className="panel"><header className="panel-heading"><h2>Gói và minh chứng mô phỏng</h2></header>
      <div className="table-wrap opportunity-table"><table>
        <thead><tr><th>Gói</th><th>Giờ</th><th>Vốn</th><th>Lý do</th></tr></thead>
        <tbody>{scenario.tenders.map(item => <tr key={item.id}><th scope="row">{item.id} · {item.name}
          <small><a className="row-link" href={'#evidence-' + item.evidence}>Minh chứng {item.evidence}</a></small></th>
          <td>{item.hours} giờ</td><td>{money(item.capital)}</td><td>{result?.reasons[item.id] ?? 'Chờ mô phỏng'}</td></tr>)}</tbody>
      </table></div>
      <div className="bid-profile-grid">{scenario.evidence.map(item => <label key={item.id} id={'evidence-' + item.id} className="filter-field">
        {item.id} · {item.name}<select value={item.status} disabled={busy} onChange={event => void changeEvidence(item.id, event.target.value as EvidenceStatus)}>
          {Object.entries(names).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select></label>)}</div>
    </section>
  </>
}
