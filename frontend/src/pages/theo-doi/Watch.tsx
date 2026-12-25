import { useState } from 'react'
import type { FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useBidData } from '@/bidApi'
import { formatTime } from '@/procurementFormat'
import { noticeUrl } from '@/routes'
import { Bars, Field, Select, notices, tally } from '../shared/records'
import type { Notice } from '../shared/records'

type Rule = { id: string; name: string; query: string; province: string; active: boolean; checked: boolean; matches: Notice[]; checkedAt?: string; checkKind?: 'baseline' | 'comparison' }
type Change = { id: string; row: Notice; before?: Notice; kind: string; rules: string[]; read: boolean; detectedAt?: string }
type WatchState = { rules: Rule[]; events: Change[]; checkedAt?: string }
const storageKey = 'bidsphere:local-watch:v1'
const initialState: WatchState = { rules: [], events: [] }

function readWatch(): WatchState {
  try { return JSON.parse(localStorage.getItem(storageKey) ?? 'null') ?? initialState }
  catch { return initialState }
}

export function Watch() {
  const [state, setState] = useState(readWatch)
  const [edit, setEdit] = useState<Rule>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [onlyUnread, setUnread] = useState(true)
  const [kind, setKind] = useState('')
  const tracked = useBidData<{ items: { code: string }[] }>('bid-workspace/cases')
  const initial = new URLSearchParams(location.search)
  function persist(next: WatchState) {
    localStorage.setItem(storageKey, JSON.stringify(next))
    setState(next)
  }
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    const rule: Rule = {
      id: edit?.id ?? crypto.randomUUID(), name: String(values.get('name')).trim(), query: String(values.get('query')).trim(),
      province: String(values.get('province')).trim(), active: edit?.active ?? true, checked: false, matches: [],
    }
    if (!rule.name) return
    try {
      persist({ ...state, rules: [...state.rules.filter(item => item.id !== rule.id), rule] })
      setEdit(undefined); event.currentTarget.reset(); setError('')
    } catch { setError('Không thể lưu bộ lọc trong trình duyệt này.') }
  }
  async function refresh() {
    setBusy(true); setError('')
    try {
      const checkedAt = new Date().toISOString()
      const changes = new Map(state.events.map(item => [item.id, item]))
      const rules: Rule[] = []
      for (const rule of state.rules) {
        if (!rule.active) { rules.push(rule); continue }
        const result = await notices({ q: rule.query, province: rule.province })
        if (result.items.length !== result.total) throw new Error('Tập theo dõi quá rộng. Hãy thu hẹp từ khóa hoặc địa bàn.')
        if (rule.checked) for (const row of result.items) {
          const before = rule.matches.find(item => item.code === row.code)
          const kinds = !before ? ['Thông báo mới'] : [
            ...(before.version !== row.version ? ['Đổi bản lưu'] : []),
            ...(before.closes_at !== row.closes_at ? ['Đổi hạn'] : []),
            ...(before.has_award !== 1 && row.has_award === 1 ? ['Có kết quả'] : []),
          ]
          for (const kind of kinds) {
            const id = JSON.stringify([row.code, row.version, kind, kind === 'Đổi hạn' ? row.closes_at : null])
            const prior = changes.get(id)
            changes.set(id, { id, row, before: prior?.before ?? before, kind, rules: [...new Set([...(prior?.rules ?? []), rule.name])], read: prior?.read ?? false, detectedAt: prior?.detectedAt ?? checkedAt })
          }
        }
        rules.push({ ...rule, checked: true, matches: result.items, checkedAt, checkKind: rule.checked ? 'comparison' : 'baseline' })
      }
      persist({ rules, events: [...changes.values()], checkedAt })
    } catch (failure) { setError((failure as Error).message) }
    finally { setBusy(false) }
  }
  const trackedCodes = new Set(tracked.data?.items.map(item => item.code))
  const priority = (event: Change) => trackedCodes.has(event.row.code) && ['Đổi hạn', 'Đổi bản lưu'].includes(event.kind) ? 1 : 0
  const inbox = state.events.filter(event => !onlyUnread || !event.read)
  const types = tally(inbox, event => event.kind)
  const events = inbox.filter(event => !kind || event.kind === kind)
    .reverse().sort((a, b) => priority(b) - priority(a))
  const stamp = (event: Change) => event.detectedAt ? formatTime(event.detectedAt) : 'Chưa ghi thời điểm phát hiện'

  return <div className="records-page page-density watch-page">
    <section className="panel"><div className="watch-summary"><div className="panel-heading"><h2>Theo dõi bản lưu</h2>
      <p>Bộ lọc lưu trên trình duyệt này. Lần kiểm đầu lấy mốc ban đầu. Các lần kiểm sau so với mốc đã lưu.</p></div>
      {state.checkedAt && <p role="status">Kiểm thủ công gần nhất {formatTime(state.checkedAt)}.</p>}
      {!state.rules.length && <a className="row-link" href="#bo-loc-theo-doi-moi">Tạo bộ lọc đầu tiên</a>}
      <Button disabled={busy || !state.rules.some(rule => rule.active)} onClick={refresh}>{busy ? 'Đang kiểm…' : 'Kiểm tra thay đổi'}</Button>
      </div>
      {error && <p className="failure" role="alert">{error}</p>}
    </section>
    <div className="records-split">
      <section className="panel">
        <div className="panel-heading"><h2>Hộp thông báo</h2></div>
        <div className="records-actions">
          <Select label="Trạng thái đọc" value={onlyUnread ? 'new' : 'all'} options={ [['new', 'Chưa đọc'], ['all', 'Tất cả']] } onChange={value => setUnread(value === 'new')} />
          <Select label="Loại thay đổi" value={kind} options={ [['', 'Tất cả'], ...['Thông báo mới', 'Đổi bản lưu', 'Đổi hạn', 'Có kết quả'].map(value => [value, value] as const)] } onChange={setKind} />
        </div>
        {inbox.length >= 5 && types.length >= 2 && <Bars label="Lọc sự kiện đã ghi nhận theo loại"
          values={types} selected={kind} onSelect={setKind} />}
        <p>{events.length} sự kiện trong bộ lọc · {events.filter(event => !event.read).length} chưa đọc.</p>
        {events.length ? <ul className="records-list">{events.map(event => <li key={event.id}>
          <strong>{event.kind} · {event.row.name}</strong><small>{event.row.code} · {event.rules.join(', ')} · {stamp(event)}{priority(event) ? ' · Gói đang rà' : ''}</small>
          {event.kind === 'Đổi hạn' && <p>{event.before?.closes_at ? formatTime(event.before.closes_at) : 'Chưa rõ'} → {event.row.closes_at ? formatTime(event.row.closes_at) : 'Chưa rõ'} (theo bản lưu)</p>}
          {event.kind === 'Đổi bản lưu' && <p>Bản {event.before?.version ?? 'chưa rõ'} → Bản {event.row.version}</p>}
          <div className="records-actions">
            <a className="row-link" href={noticeUrl(event.row.code, event.row.version)}>Mở bản {event.row.version}</a>
            {event.before && event.before.version !== event.row.version && <a className="row-link" href={noticeUrl(event.before.code, event.before.version)}>Mở bản cũ {event.before.version}</a>}
            {!event.read && <Button disabled={busy} variant="outline" size="sm" onClick={() => {
              try { persist({ ...state, events: state.events.map(item => item.id === event.id ? { ...item, read: true } : item) }) }
              catch { setError('Không thể lưu trạng thái đã đọc.') }
            }}>Đánh dấu đã đọc</Button>}
          </div>
        </li>)}</ul> : <p className="empty">Chưa có sự kiện trong phạm vi đang xem.</p>}
      </section>
      <section className="panel">
        <div className="panel-heading"><h2>Bộ lọc đã lưu</h2></div>
        <form key={edit?.id ?? 'new'} className="records-list" onSubmit={save}>
          <Field label="Tên bộ lọc"><Input id="bo-loc-theo-doi-moi" name="name" required maxLength={80} defaultValue={edit?.name} /></Field>
          <Field label="Từ khóa hoặc mã gói"><Input name="query" maxLength={200} defaultValue={edit?.query ?? initial.get('q') ?? ''} /></Field>
          <Field label="Địa bàn"><Input name="province" maxLength={120} defaultValue={edit?.province ?? initial.get('province') ?? ''} /></Field>
          <Button disabled={busy} type="submit">{edit ? 'Lưu cập nhật' : 'Tạo bộ lọc'}</Button>
          {edit && <Button type="button" variant="outline" onClick={() => setEdit(undefined)}>Hủy sửa</Button>}
        </form>
        <ul className="records-list">{state.rules.map(rule => <li key={rule.id}>
          <strong>{rule.name}</strong><small>{rule.active ? 'Đang bật' : 'Tạm dừng'} · {rule.checked ? rule.matches.length + ' mã ở lần kiểm gần nhất' : 'Chưa kiểm'}</small>
          {rule.checkedAt && <small>{rule.checkKind === 'baseline' ? 'Lấy mốc' : 'Đã đối chiếu'} · {formatTime(rule.checkedAt)}</small>}
          <div className="records-actions"><Button disabled={busy} variant="outline" size="sm" onClick={() => setEdit(rule)}>Sửa</Button>
            <Button disabled={busy} variant="outline" size="sm" onClick={() => {
              try { persist({ ...state, rules: state.rules.map(item => item.id === rule.id ? { ...item, active: !item.active } : item) }) }
              catch { setError('Không thể lưu trạng thái bộ lọc.') }
            }}>{rule.active ? 'Tạm dừng' : 'Bật lại'}</Button>
            <a className="row-link" href={'/co-hoi?' + new URLSearchParams({ q: rule.query, province: rule.province })}>Xem kết quả</a>
          </div>
        </li>)}</ul>
      </section>
    </div>
  </div>
}
