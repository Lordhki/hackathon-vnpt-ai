import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Bars, Field, Loading, RecordTable, Scope, SearchFilters, Select, loadDetailed, noticeColumns, tally, useRecords } from '../shared/records'
import type { NoticeDetail } from '../shared/records'

const roleOptions = [['investor', 'Chủ đầu tư'], ['buyer', 'Bên mời thầu'], ['contractor', 'Nhà thầu trúng']] as const
const identity = (row: NoticeDetail, role: string): [string, string][] => {
  if (role === 'contractor') {
    const codes = row.award_winner_codes ?? []
    const names = row.award_winners ?? []
    return codes.map((code, index) => [code, codes.length === 1 && names.length === 1 ? names[index] : code])
  }
  const [code, name] = role === 'buyer' ? [row.procuring_entity_code, row.procuring_entity] : [row.investor_code, row.investor_name]
  return code ? [[code, name || code]] : []
}

export function Organizations() {
  const [query, setQuery] = useState('')
  const initial = new URLSearchParams(location.search)
  const [role, setRole] = useState(initial.get('role') ?? 'investor')
  const [term, setTerm] = useState('')
  const [a, setA] = useState(initial.get('code') ?? '')
  const [b, setB] = useState('')
  const [month, setMonth] = useState('')
  const snapshot = useRecords(query, loadDetailed)
  const all = snapshot.data?.rows ?? []
  const orgs = new Map(all.flatMap(row => identity(row, role)))
  const options: [string, string][] = [...orgs].filter(([code, name]) => !term || (code + ' ' + name).toLocaleLowerCase('vi').includes(term.toLocaleLowerCase('vi')) || code === a || code === b)
    .map(([code, name]) => [code, name === code ? code : name + ' · ' + code])
  const group = (code: string) => code ? all.filter(row => identity(row, role).some(([id]) => id === code)) : []
  const first = group(a)
  const second = group(b)
  const byMonth = tally(first, row => row.published_on?.slice(0, 7) ?? '').sort(([left], [right]) => left.localeCompare(right))
  const filtered = month ? first.filter(row => row.published_on?.startsWith(month)) : first
  const contact = (code: string) => {
    setA(code); setMonth('')
    history.replaceState(null, '', '/phan-tich/to-chuc?' + new URLSearchParams({ role, ...(code ? { code } : {}) }))
  }
  return <div className="records-page">
    <section className="panel"><div className="panel-heading"><h2>Tra cứu theo vai trò</h2></div>
      <SearchFilters initial={query} onSearch={value => { setQuery(value); setMonth('') }} />
      <div className="records-actions">
        <Select label="Vai trò" value={role} options={roleOptions} onChange={value => {
          setRole(value); setA(''); setB(''); setMonth('')
          history.replaceState(null, '', '/phan-tich/to-chuc?' + new URLSearchParams({ role: value }))
        }} />
        <Field label="Tên hoặc mã tổ chức"><Input value={term} onChange={event => setTerm(event.target.value)} /></Field>
      </div>
    </section>
    {snapshot.data ? <>
      <section className="panel">
        <Scope total={snapshot.data.total} seen={all.length} asOf={snapshot.data.asOf} />
        {(snapshot.data.failed > 0 || snapshot.data.limited) && <p role="status">Một số bản chi tiết chưa đọc được hoặc nằm ngoài phạm vi 100 bản đầu. <Button variant="outline" onClick={snapshot.retry}>Thử lại</Button></p>}
        <div className="records-actions">
          <Select label="Tổ chức đang xem" value={a} options={ [['', 'Chọn tổ chức'], ...options] } onChange={contact} />
          <Select label="So cùng vai trò và phạm vi" value={b} options={ [['', 'Chọn tổ chức B'], ...options.filter(([id]) => id !== a)] } onChange={setB} />
        </div>
        {a ? <>
          <h2>{orgs.get(a) ?? a}</h2>
          <p>{a} · {first.length} mã ghi nhận · {first.filter(row => row.has_award === 1).length}/{first.length} mã có kết quả.</p>
          {first.length > 0 && <a className="row-link" href={'/phan-tich/thi-truong?' + new URLSearchParams({ ...Object.fromEntries(new URLSearchParams(query)), [role]: a }) + '#bao-cao'}>Xem báo cáo theo tổ chức</a>}
          {role === 'contractor' && <p>Phạm vi chỉ có kết quả trúng đã ghi nhận. Lượt dự và thua chưa có dữ liệu để tính tỷ lệ.</p>}
          {b && b !== a && <RecordTable title="So sánh tổ chức" items={[{ label: 'Số mã quan sát', first: first.length, second: second.length }, { label: 'Có ghi nhận kết quả', first: first.filter(row => row.has_award === 1).length, second: second.filter(row => row.has_award === 1).length }]}
            rowKey={row => row.label} columns={[
              { label: 'Chỉ tiêu', render: row => row.label },
              { label: orgs.get(a) === orgs.get(b) ? a : orgs.get(a) ?? a, render: row => row.first },
              { label: orgs.get(a) === orgs.get(b) ? b : orgs.get(b) ?? b, render: row => row.second },
            ]} />}
          {!!byMonth.length && <Bars label="Lọc lịch sử theo tháng đăng" values={byMonth} selected={month} onSelect={setMonth} />}
        </> : <p>Chọn tổ chức theo mã để xem lịch sử. Có {options.length} định danh trong phạm vi tra cứu.</p>}
      </section>
      {a && <section className="panel"><div className="panel-heading"><h2>Lịch sử thông báo</h2><p>{month || 'Toàn bộ kỳ'} · {filtered.length} mã</p></div>
        <RecordTable key={a + month + query} title="Thông báo của tổ chức" items={filtered} columns={noticeColumns} rowKey={row => row.code} />
      </section>}
    </> : <Loading {...snapshot} />}
  </div>
}
