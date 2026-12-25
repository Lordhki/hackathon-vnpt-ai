import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { noticeUrl } from '@/routes'
import { Bars, Loading, RecordTable, Scope, SearchFilters, Select, exportCsv, loadSnapshot, noticeColumns, tally, useRecords } from '../shared/records'

export function Market() {
  const [query, setQuery] = useState(location.search.slice(1))
  const [period, setPeriod] = useState('month')
  const [selected, setSelected] = useState('')
  const [report, setReport] = useState(location.hash === '#bao-cao')
  const snapshot = useRecords(query, loadSnapshot)
  const rows = snapshot.data?.items ?? []
  const bucket = (date: string) => !date ? 'Chưa lưu ngày' : period === 'quarter'
    ? date.slice(0, 4) + ' Q' + Math.ceil(Number(date.slice(5, 7)) / 3) : date.slice(0, 7)
  const current = selected ? rows.filter(row => bucket(row.published_on) === selected) : rows
  const periodCounts = tally(rows, row => bucket(row.published_on)).sort(([a], [b]) => a.localeCompare(b))
  const awarded = current.filter(row => row.has_award === 1).length
  function exportReport() {
    exportCsv('bidsphere-bao-cao.csv', [
      ['Bản lưu gần nhất', snapshot.data?.asOf ?? '', 'Kỳ đã chọn', selected || 'Toàn bộ', 'Bộ lọc', query],
      ['Mã', 'Bản', 'Tên', 'Ngày đăng', 'Lĩnh vực', 'Kết quả đã ghi nhận', 'Nguồn'],
      ...current.map(row => [row.code, row.version, row.name, row.published_on, row.sector, row.has_award === 1 ? 'Có' : '', location.origin + noticeUrl(row.code, row.version)]),
    ])
  }
  return <section className="records-page">
    <section className="panel records-report-controls"><div className="panel-heading"><h2>Phạm vi thị trường</h2></div>
      <SearchFilters initial={query} onSearch={next => {
        setSelected(''); setQuery(next); history.replaceState(null, '', '/phan-tich/thi-truong' + (next ? '?' + next : ''))
      }} />
      <Select label="Cấp thời gian" value={period} onChange={value => { setPeriod(value); setSelected('') }} options={ [['month', 'Tháng'], ['quarter', 'Quý']] } />
    </section>
    {snapshot.data ? <>
      <section className="panel records-report-controls"><div className="panel-heading"><h2>Thông báo theo {period === 'quarter' ? 'quý' : 'tháng'} đăng</h2></div>
        <Scope total={snapshot.data.total} seen={rows.length} asOf={snapshot.data.asOf} />
        {periodCounts.length ? <Bars label="Lọc bảng theo kỳ đăng" values={periodCounts} selected={selected} onSelect={setSelected} /> : <p className="empty">Chưa có thông báo theo phạm vi này.</p>}
      </section>
      <section className={report ? 'panel' : 'panel records-report-controls'}>
        <div className="panel-heading"><h2>{report ? 'Xem trước báo cáo' : 'Gói trong phạm vi'}</h2>
          <p>{selected || 'Toàn bộ kỳ'} · {current.length} mã · {awarded}/{current.length} mã có ghi nhận kết quả.</p></div>
        <div className="records-actions records-report-controls">
          {selected && <Button variant="outline" onClick={() => setSelected('')}>Xóa lọc kỳ</Button>}
          <Button variant="outline" aria-pressed={report} onClick={() => setReport(!report)}>{report ? 'Đóng xem trước' : 'Xem trước báo cáo'}</Button>
          {report && <><Button onClick={exportReport}>Xuất CSV</Button><Button variant="outline" onClick={() => window.print()}>In hoặc lưu PDF</Button></>}
        </div>
        {report && <Scope total={snapshot.data.total} seen={rows.length} asOf={snapshot.data.asOf} />}
        <div className="records-report-controls">
          <RecordTable key={selected + query} title="Thông báo trong kỳ" items={current} columns={noticeColumns} rowKey={row => row.code} />
        </div>
        {report && <table className="records-print-table">
          <caption>Danh sách nguồn · {current.length} mã</caption>
          <thead><tr>{noticeColumns.map(column => <th key={column.label} scope="col">{column.label}</th>)}</tr></thead>
          <tbody>{current.map(row => <tr key={row.code}>{noticeColumns.map(column => <td key={column.label}>{column.render(row)}</td>)}</tr>)}</tbody>
        </table>}
      </section>
    </> : <Loading {...snapshot} />}
  </section>
}
