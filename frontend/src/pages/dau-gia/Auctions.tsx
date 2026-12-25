import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { formatPrice, formatTime } from '@/procurementFormat'
import { Field, RecordTable, Select } from '../shared/records'

const organizer = { code: 'DEMO-TC-01', name: 'Chọn tổ chức đấu giá thiết bị văn phòng', province: 'Hà Nội',
  type: 'Thiết bị', source: 'Tài sản công', deadline: '2027-01-09', previous: '', day: '2027-01-06',
  start: null, deposit: null, award: null, status: 'Đang nhận hồ sơ', result: false }
const demo = [
  { code: 'DEMO-XE-01', name: 'Lô ô tô bàn giao thi hành án', province: 'Hà Nội', type: 'Ô tô', source: 'Thi hành án', deadline: '2027-01-14', previous: '2027-01-10', day: '2027-01-18', start: 220000000, deposit: 33000000, award: null, status: 'Đổi lịch', result: false },
  { code: 'DEMO-DAT-01', name: 'Quyền sử dụng đất · Lô 1', province: 'Đà Nẵng', type: 'Đất', source: 'Tài sản công', deadline: '2026-12-19', previous: '', day: '2026-12-22', start: 1200000000, deposit: 180000000, award: 1320000000, status: 'Thành công', result: true },
  { code: 'DEMO-DAT-02', name: 'Quyền sử dụng đất · Lô 2', province: 'Đà Nẵng', type: 'Đất', source: 'Tài sản công', deadline: '2026-12-19', previous: '', day: '2026-12-22', start: 1400000000, deposit: 210000000, award: null, status: 'Chưa công bố giá', result: true },
]
export function Auctions() {
  const [enabled, setEnabled] = useState(location.hash === '#xem-thu')
  const [mode, setMode] = useState('notice')
  const [term, setTerm] = useState('')
  const [province, setProvince] = useState('')
  const [type, setType] = useState('')
  const [source, setSource] = useState('')
  const [before, setBefore] = useState('')
  const [dateField, setDateField] = useState<'deadline' | 'day'>('deadline')
  const [chosen, setChosen] = useState<typeof demo[number] | typeof organizer>()
  const items = (enabled ? mode === 'organizer' ? [organizer] : demo : []).filter(row => (mode !== 'result' || row.result)
    && (!type || row.type === type) && (!source || row.source === source)
    && (!province || row.province.toLowerCase().includes(province.trim().toLowerCase()))
    && (!term || (row.code + ' ' + row.name).toLowerCase().includes(term.trim().toLowerCase()))
    && (!before || row[dateField] <= before)).sort((a,b) => a[dateField].localeCompare(b[dateField]))
  return <div className="records-page page-density auction-page">
    <section className="panel"><div className="panel-heading"><h2>Tra cứu tài sản và kết quả</h2>
      <p>{enabled ? 'Dữ liệu mô phỏng · Một dòng là một lô.' : 'Chưa nối nguồn thông báo và kết quả đấu giá.'}</p></div>
      <Button variant="outline" aria-pressed={enabled} onClick={() => { setEnabled(!enabled); setChosen(undefined) }}>{enabled ? 'Tắt dữ liệu mô phỏng' : 'Xem thử với dữ liệu mô phỏng'}</Button>
      {enabled && <div className="records-actions auction-filters">
        <Select label="Loại hồ sơ" value={mode} options={ [['notice', 'Thông báo'], ['result', 'Kết quả'], ['organizer', 'Lựa chọn tổ chức đấu giá']] } onChange={value => { setMode(value); setChosen(undefined) }} />
        <Field label="Tên hoặc mã tài sản"><Input value={term} onChange={event => setTerm(event.target.value)} /></Field>
        <Field label="Tỉnh hoặc thành phố"><Input value={province} onChange={event => setProvince(event.target.value)} /></Field>
        <Select label="Loại tài sản" value={type} options={ [['', 'Tất cả'], ['Đất','Đất'], ['Ô tô','Ô tô'], ['Thiết bị','Thiết bị']] } onChange={setType} />
        <Select label="Nguồn" value={source} options={ [['','Tất cả'],['Thi hành án','Thi hành án'],['Ngân hàng','Ngân hàng'],['Tài sản công','Tài sản công']] } onChange={setSource} />
        <Select label="Mốc lọc và sắp xếp" value={dateField} options={ [['deadline','Hạn đăng ký'],['day','Ngày tổ chức']] } onChange={value => setDateField(value === 'day' ? 'day' : 'deadline')} />
        <Field label="Mốc đến ngày"><Input type="date" value={before} onChange={event => setBefore(event.target.value)} /></Field>
      </div>}
      {!enabled && <p className="empty">Chưa có tập dữ liệu đã kết nối.</p>}
    </section>
    {enabled && <div className="page-side-layout">
      {chosen && <section className="panel" id="auction-detail" tabIndex={-1}>
        <div className="panel-heading"><h2>{chosen.name}</h2><p>{chosen.code} · Dữ liệu mô phỏng · {chosen.province}</p></div>
        <dl className="records-readout">
          <div><dt>Trạng thái</dt><dd>{chosen.status}</dd></div>
          <div><dt>Nguồn mô phỏng</dt><dd>{chosen.source}</dd></div>
          <div><dt>Ngày tổ chức</dt><dd>{formatTime(chosen.day)}</dd></div>
          <div><dt>Hạn đăng ký hiện tại</dt><dd>{formatTime(chosen.deadline)}</dd></div>
          {chosen.code === organizer.code ? <div><dt>Quyết định chọn đơn vị</dt><dd>Chưa công bố</dd></div> : <>
            <div><dt>Giá khởi điểm</dt><dd>{formatPrice(chosen.start,'VND')}</dd></div>
            <div><dt>Tiền đặt trước</dt><dd>{formatPrice(chosen.deposit,'VND')}</dd></div>
            <div><dt>Giá trúng</dt><dd>{chosen.award === null ? 'Chưa công bố' : formatPrice(chosen.award,'VND')}</dd></div>
          </>}
        </dl>
        {chosen.start != null && chosen.award != null && <figure className="auction-price-comparison">
          <figcaption>So giá của lô đang xem · Dữ liệu mô phỏng</figcaption>
          {([['Giá khởi điểm', chosen.start], ['Giá trúng', chosen.award]] as const).map(([label, value]) =>
            <div key={label} className="resource-use">
              <div><strong>{label}</strong><span>{formatPrice(value, 'VND')}</span></div>
              <meter min={0} max={Math.max(chosen.start ?? 0, chosen.award ?? 0, 1)} value={value} aria-label={label} />
            </div>)}
        </figure>}
        {chosen.previous && <details>
          <summary className="row-link">Lịch sử đổi lịch</summary>
          <p>Hạn cũ {formatTime(chosen.previous)}. Lịch tổ chức {formatTime(chosen.day)}.</p>
        </details>}
        <Button variant="outline" onClick={() => setChosen(undefined)}>Về danh sách</Button>
      </section>}
      <section className="panel"><h2>Danh sách {mode === 'result' ? 'kết quả' : 'hồ sơ'}</h2>
        <RecordTable key={mode + term + province + type + source + before + dateField} title="Hồ sơ đấu giá" items={items} rowKey={row => row.code}
          empty="Không có hồ sơ khớp bộ lọc."
          columns={[
            { label: 'Tài sản', render: row => <><button className="row-link" onClick={() => { setChosen(row); requestAnimationFrame(() => document.getElementById('auction-detail')?.focus()) }}>{row.name}</button><small>{row.code} · {row.source}</small></> },
            { label: 'Nơi có tài sản', render: row => row.province },
            { label: dateField === 'deadline' ? 'Hạn đăng ký' : 'Ngày tổ chức', render: row => formatTime(row[dateField]) },
            { label: mode === 'organizer' ? 'Trạng thái' : mode === 'result' ? 'Giá trúng' : 'Giá khởi điểm', render: row => mode === 'organizer' ? row.status
              : mode === 'result' && row.award === null ? 'Chưa công bố' : formatPrice(mode === 'result' ? row.award : row.start, 'VND') },
          ]} />
      </section>
    </div>}
  </div>
}
