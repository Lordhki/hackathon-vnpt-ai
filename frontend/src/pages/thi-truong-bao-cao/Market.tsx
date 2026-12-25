import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { formatDate } from '@/procurementFormat'
import { noticeUrl } from '@/routes'
import './market.css'
import { Bars, Loading, RecordTable, Scope, SearchFilters, Select, exportCsv, loadSnapshot, noticeColumns, tally, useRecords } from '../shared/records'

export function Market() {
  const [query, setQuery] = useState(location.search.slice(1))
  const [period, setPeriod] = useState('month')
  const [selected, setSelected] = useState('')
  const [sector, setSector] = useState('')
  const [report, setReport] = useState(location.hash === '#bao-cao')
  const snapshot = useRecords(query, loadSnapshot)
  const rows = snapshot.data?.items ?? []
  const bucket = (date: string) => !date ? '' : period === 'quarter'
    ? date.slice(0, 4) + ' Q' + Math.ceil(Number(date.slice(5, 7)) / 3) : date.slice(0, 7)
  const withinPeriod = selected ? rows.filter(row => bucket(row.published_on) === selected) : rows
  const current = sector ? withinPeriod.filter(row => (row.sector || 'Chưa phân loại') === sector) : withinPeriod
  const sectors = tally(withinPeriod, row => row.sector || 'Chưa phân loại').sort((a, b) => b[1] - a[1])
  const publicationDays = current.map(row => row.published_on).filter(Boolean).sort()
  const periodDays = publicationDays.length ? [publicationDays[0], publicationDays[publicationDays.length - 1]].map(formatDate).join(' – ') : 'Chưa có ngày đăng'
  const periodCounts = tally(rows, row => bucket(row.published_on)).sort(([a], [b]) => a.localeCompare(b))
  const undated = rows.filter(row => !row.published_on).length
  const awarded = current.filter(row => row.has_award === 1).length
  function exportReport() {
    exportCsv('bidsphere-bao-cao.csv', [
      ['Bản lưu gần nhất', snapshot.data?.asOf ?? '', 'Kỳ đã chọn', selected || 'Toàn bộ', 'Bộ lọc', query, 'Lĩnh vực đã chọn', sector],
      ['Mã', 'Bản', 'Tên', 'Ngày đăng', 'Lĩnh vực', 'Kết quả đã ghi nhận', 'Nguồn'],
      ...current.map(row => [row.code, row.version, row.name, row.published_on, row.sector, row.has_award === 1 ? 'Có' : '', location.origin + noticeUrl(row.code, row.version)]),
    ])
  }
  return <section className="records-page market-page">
    <section className="panel records-report-controls market-filters"><div className="panel-heading"><h2>Phạm vi thị trường</h2></div>
      <div className="market-filter-controls">
        <SearchFilters initial={query} onSearch={next => {
          setSelected(''); setSector(''); setQuery(next); history.replaceState(null, '', '/phan-tich/thi-truong' + (next ? '?' + next : ''))
        }} />
        <Select label="Cấp thời gian" value={period} onChange={value => { setPeriod(value); setSelected(''); setSector('') }} options={ [['month', 'Tháng'], ['quarter', 'Quý']] } />
      </div>
    </section>
    {snapshot.data ? <>
      <section className="panel records-report-controls market-summary" aria-labelledby="market-summary-title">
        <div className="panel-heading"><h2 id="market-summary-title">Tổng quan thị trường</h2></div>
        <dl className="records-readout">
          <div><dt>Mã thông báo trong phạm vi</dt><dd>{current.length}</dd></div>
          <div><dt>Ngày đăng quan sát được</dt><dd>{periodDays}</dd></div>
          <div><dt>Có ghi nhận kết quả</dt><dd>{awarded}/{current.length}</dd></div>
        </dl>
        <Scope total={snapshot.data.total} seen={rows.length} asOf={snapshot.data.asOf} />
      </section>
      <div className={report ? 'market-results market-results-report' : 'market-results'}>
        <section className="panel records-report-controls market-breakdown">
          <div className="panel-heading"><h2>{periodCounts.length > 1 ? 'Quy mô bản lưu theo kỳ đăng' : 'Cơ cấu thông báo theo lĩnh vực'}</h2></div>
          {periodCounts.length > 1 ? <>
            <Bars vertical label="Lọc bảng theo kỳ đăng" values={periodCounts} selected={selected} onSelect={value => { setSelected(value); setSector('') }} />
            <small>Đếm mã theo kỳ đăng có bản lưu. Kỳ vắng bản ghi chưa xác định độ phủ.</small>
          </> : periodCounts.length === 1 && <p>Số mã theo lĩnh vực trong kỳ quan sát.</p>}
          {undated > 0 && <small>{undated} mã chưa lưu ngày đăng, chỉ tính trong phạm vi toàn bộ kỳ.</small>}
          {sectors.length ? <Bars label="Lọc bảng theo lĩnh vực" values={sectors} selected={sector} onSelect={setSector} />
            : <p className="empty">Chưa có thông báo theo phạm vi này.</p>}
        </section>
        <section className={report ? 'panel market-list' : 'panel market-list records-report-controls'}>
          <div className="panel-heading"><h2>{report ? 'Xem trước báo cáo' : 'Gói trong phạm vi'}</h2>
            <p>{selected || 'Toàn bộ kỳ'}{sector ? ' · ' + sector : ''} · {current.length} mã · {awarded}/{current.length} mã có ghi nhận kết quả.</p></div>
          <div className="records-actions records-report-controls">
            {selected && <Button variant="outline" onClick={() => { setSelected(''); setSector('') }}>Xóa lọc kỳ</Button>}
            {sector && <Button variant="outline" onClick={() => setSector('')}>Xóa lọc lĩnh vực</Button>}
            <Button variant="outline" aria-pressed={report} onClick={() => setReport(!report)}>{report ? 'Đóng xem trước' : 'Xem trước báo cáo'}</Button>
            {report && <><Button onClick={exportReport}>Xuất CSV</Button><Button variant="outline" onClick={() => window.print()}>In hoặc lưu PDF</Button></>}
          </div>
          {report && <Scope total={snapshot.data.total} seen={rows.length} asOf={snapshot.data.asOf} />}
          <div className="records-report-controls">
            <RecordTable key={selected + sector + query} title="Thông báo trong kỳ" items={current} columns={noticeColumns} rowKey={row => row.code} />
          </div>
          {report && <table className="records-print-table">
            <caption>Danh sách nguồn · {current.length} mã</caption>
            <thead><tr>{noticeColumns.map(column => <th key={column.label} scope="col">{column.label}</th>)}</tr></thead>
            <tbody>{current.map(row => <tr key={row.code}>{noticeColumns.map(column => <td key={column.label}>{column.render(row)}</td>)}</tr>)}</tbody>
          </table>}
        </section>
      </div>
    </> : <Loading {...snapshot} />}
  </section>
}
