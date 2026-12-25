import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { PriceDistribution } from '../shared/PriceDistribution'
import { formatPrice, formatTime } from '@/procurementFormat'
import { Bars, Field, RecordTable, Select, quantile, tally } from '../shared/records'

const demo = [
  { id: 'YT-01', active: 'Paracetamol', drug: 'Thuốc mẫu A', unit: 'Viên', specification: '500 mg · Viên nén · Hộp 100', date: '2026-11-18', buyer: 'Cơ sở Y tế mẫu A', supplier: 'Nhà thầu mẫu X', price: 680, quantity: 1000 },
  { id: 'YT-02', active: 'Paracetamol', drug: 'Thuốc mẫu A', unit: 'Viên', specification: '500 mg · Viên nén · Hộp 100', date: '2026-12-02', buyer: 'Cơ sở Y tế mẫu A', supplier: 'Nhà thầu mẫu Y', price: 720, quantity: 1200 },
  { id: 'YT-03', active: 'Paracetamol', drug: 'Thuốc mẫu A', unit: 'Viên', specification: '500 mg · Viên nén · Hộp 100', date: '2026-12-05', buyer: 'Cơ sở Y tế mẫu B', supplier: 'Nhà thầu mẫu X', price: 700, quantity: 1800 },
  { id: 'YT-04', active: 'Paracetamol', drug: 'Thuốc mẫu A', unit: 'Gói', specification: '250 mg · Bột uống · Hộp 20', date: '2026-12-05', buyer: 'Cơ sở Y tế mẫu B', supplier: 'Nhà thầu mẫu Y', price: 920, quantity: 800 },
]
const group = (row: typeof demo[number]) => row.active + ' · ' + row.specification + ' · ' + row.unit
export function Medical() {
  const [enabled, setEnabled] = useState(location.hash === '#xem-thu')
  const [term, setTerm] = useState('')
  const [spec, setSpec] = useState(() => enabled ? group(demo[0]) : '')
  const [buyer, setBuyer] = useState('')
  const [month, setMonth] = useState('')
  const [source, setSource] = useState<typeof demo[number]>()
  const candidates = (enabled ? demo : []).filter(row => (!buyer || row.buyer === buyer) &&
    (row.drug + ' ' + row.active + ' ' + row.id).toLowerCase().includes(term.trim().toLowerCase()))
  const groups = tally(candidates, group)
  const scoped = spec ? candidates.filter(row => group(row) === spec) : []
  const rows = month ? scoped.filter(row => row.date.startsWith(month)) : scoped
  const [rank, setRank] = useState<{ role: 'buyer' | 'supplier'; name: string }>()
  const visible = rank ? rows.filter(row => row[rank.role] === rank.name) : rows
  function openSource(row: typeof demo[number]) {
    setSource(row)
    requestAnimationFrame(() => document.getElementById('medical-source')?.focus())
  }
  function resetSelection(value: string) {
    setSpec(value); setMonth(''); setRank(undefined); setSource(undefined)
  }
  return <div className="records-page page-density medical-page">
    <section className="panel">
      <div className="panel-heading"><h2>Tra cứu hoạt chất và quy cách</h2>
        <p>{enabled ? 'Dữ liệu mô phỏng · Dòng giá mua sắm tham khảo.' : 'Chưa có nguồn kết quả theo dòng thuốc đã xác minh.'}</p></div>
      <Button variant="outline" aria-pressed={enabled} onClick={() => { setEnabled(!enabled); setBuyer(''); setTerm(''); resetSelection(enabled ? '' : group(demo[0])) }}>{enabled ? 'Tắt dữ liệu mô phỏng' : 'Xem thử với dữ liệu mô phỏng'}</Button>
      {enabled && <div className="records-actions medical-filters">
        <Field label="Tên hoạt chất, tên thuốc hoặc mã dòng"><Input value={term} onChange={event => { setTerm(event.target.value); resetSelection('') }} /></Field>
        <Select label="Cơ sở mua" value={buyer} options={ [['','Tất cả'], ...tally(enabled ? demo : [], row => row.buyer).map(([name]) => [name,name] as const)] } onChange={value => { setBuyer(value); resetSelection('') }} />
      </div>}
    </section>
    {enabled && <div className="page-side-layout">
      <section className="panel"><div className="panel-heading"><h2>Nhóm quy cách</h2><p>{groups.length} nhóm · {candidates.length} dòng giá.</p></div>
        <RecordTable title="Chọn đúng quy cách" items={groups} rowKey={([key]) => key} columns={[
          { label: 'Quy cách và đơn vị', render: ([key]) => <button className="row-link" onClick={() => { resetSelection(key) }}>{key}</button> },
          { label: 'Số dòng', render: ([, count]) => count },
          { label: 'Trung vị', render: ([key, count]) => count >= 3 ? formatPrice(quantile(candidates.filter(row => group(row) === key).map(row => row.price), .5), 'VND') : 'Chưa đủ mẫu' },
        ]} />
      </section>
      {spec && <section className="panel">
        <div className="panel-heading"><h2>{spec}</h2><p>Dữ liệu mô phỏng · {visible.length}/{scoped.length} dòng trong phạm vi đang chọn.</p></div>
        <Bars label="Số dòng giá theo tháng" values={tally(scoped, row => row.date.slice(0,7))} selected={month} onSelect={value => { setMonth(value); setRank(undefined); setSource(undefined) }} />
        {visible.length >= 3 ? <PriceDistribution title="Phân bố giá mô phỏng" unit={'VND/' + visible[0].unit} points={visible.map(row => ({
          id: row.id, label: 'Mở dòng mô phỏng ' + row.id, value: row.price, select: () => openSource(row),
        }))} /> : <p>Dải giá mô phỏng cần tối thiểu 3 dòng cùng quy cách trong phạm vi đang xem.</p>}
        {rank && <Button variant="outline" onClick={() => { setRank(undefined); setSource(undefined) }}>Bỏ lọc {rank.name}</Button>}
        <RecordTable key={spec + month + rank?.name} title="Dòng giá theo quy cách" items={visible} rowKey={row => row.id} columns={[
          { label: 'Dòng kết quả', render: row => <button className="row-link" onClick={() => openSource(row)}>{row.id} · {row.drug}</button> },
          { label: 'Ngày', render: row => formatTime(row.date) }, { label: 'Giá theo đơn vị', render: row => formatPrice(row.price,'VND') + '/' + row.unit },
          { label: 'Cơ sở mua và nhà thầu', render: row => row.buyer + ' · ' + row.supplier },
        ]} />
        <div className="records-split records-equal">
          {([['Nhà thầu', 'supplier'], ['Cơ sở mua', 'buyer']] as const).map(([title, role]) =>
            <div key={title}><h3>{title}</h3><Bars label={'Lọc theo ' + title.toLowerCase()}
              values={tally(rows, row => row[role]).sort((a, b) => b[1] - a[1])} selected={rank?.role === role ? rank.name : ''}
              onSelect={name => { setRank(name ? { role, name } : undefined); setSource(undefined) }} /></div>)}
        </div>
        {source && <div className="bid-outcome" role="status" id="medical-source" tabIndex={-1}><strong>{source.id} · Căn cứ mô phỏng</strong>
          <span>{source.specification} · {source.quantity} {source.unit} · {formatTime(source.date)}</span>
          <a className="row-link" href={'/cong-cu?' + new URLSearchParams({ mode: 'medicine', specification: source.specification, unit: source.unit, sample: source.id })}>Mở quy cách trong Dự toán</a>
        </div>}
      </section>}
    </div>}
  </div>
}
