import { useState } from 'react'
import { formatPrice, formatTime } from '@/procurementFormat'
import { noticeUrl } from '@/routes'
import { PriceDistribution } from '../shared/PriceDistribution'
import { Loading, NoticeLink, RecordTable, Scope, SearchFilters, Select, loadDetailed, useRecords } from '../shared/records'

export function ReferencePrices() {
  const initial = new URLSearchParams(location.search)
  const reference = initial.get('code')
  const [query, setQuery] = useState(initial.get('sector') ? new URLSearchParams({ sector: initial.get('sector')! }).toString() : '')
  const [mode, setMode] = useState('package')
  const [selected, setSelected] = useState<string[]>([])
  const snapshot = useRecords(mode === 'package' ? query : null, loadDetailed)
  const rows = snapshot.data?.rows ?? []
  const findReason = (row: typeof rows[number]) => {
    if (row.code === reference) return 'Gói đang đối chiếu'
    if (row.award_canceled_at) return 'Đã hủy kết quả'
    if (row.is_multi_lot !== 0) return 'Chưa xác nhận giá theo gói đơn'
    if (row.award_price == null || row.award_price === '' || !Number.isFinite(Number(row.award_price)) || Number(row.award_price) <= 0 || row.award_price_unit !== 'VND') return 'Thiếu giá trúng VND có thể so'
    return ''
  }
  const candidates = rows.filter(row => !findReason(row))
  const comparable = candidates.filter(row => selected.includes(row.code + '/' + row.version))
  return <div className="records-page page-density reference-page">
    <section className="panel">
      <div className="panel-heading"><h2>Tập mẫu giá</h2></div>
      <Select label="Cấp dữ liệu" value={mode} onChange={setMode} options={ [['package', 'Theo gói'], ['item', 'Theo mặt hàng']] } />
      {mode === 'package' && <SearchFilters initial={query} onSearch={value => { setQuery(value); setSelected([]) }} />}
    </section>
    {mode === 'item' ? <section className="panel"><h2>Đơn giá theo mặt hàng</h2><p>Kho hiện tại chưa có dòng quyết định chứa model, quy cách, đơn vị, thuế và đơn giá đã xác minh. Dữ liệu xem thử theo quy cách thuốc có ở <a className="row-link" href="/y-te">Y tế</a>.</p></section>
    : snapshot.data ? <div className="page-side-layout">
      <section className="panel"><div className="panel-heading"><h2>Giá trúng đã ghi nhận</h2></div>
        <Scope total={snapshot.data.total} seen={rows.length} asOf={snapshot.data.asOf} />
        <p>{candidates.length} dòng ứng viên theo gói đơn · VND{reference ? ' · Loại mã đối chiếu ' + reference : ''}.</p>
        {snapshot.data.failed > 0 && <p role="status">{snapshot.data.failed} chi tiết tải lỗi. <button className="row-link" onClick={snapshot.retry}>Thử lại</button></p>}
        <p>{comparable.length}/{candidates.length} ứng viên đã được chọn vào tập so giá.</p>
        {comparable.length >= 5 ? <>
          <PriceDistribution title="Phân bố giá trúng của các gói đã đối chiếu" points={comparable.map(row => ({
            id: row.code, value: Number(row.award_price), label: 'Mở bản lưu ' + row.version + ' của ' + row.code,
            href: noticeUrl(row.code, row.version) + '#tai-lieu',
          }))} />
          <p>Dải là mô tả của tập đã chọn. Với ít mẫu, thêm hoặc bỏ một dòng có thể làm đổi phân vị đáng kể.</p>
        </> : <p>Chưa đủ điều kiện tính dải. Cần xác nhận ít nhất 5 dòng đã đối chiếu phạm vi công việc, thuế và đơn vị tại nguồn.</p>}
        <details><summary>Mẫu bị loại ({rows.length - candidates.length})</summary>
          <RecordTable key={query} title="Lý do loại mẫu" items={rows.filter(findReason)} rowKey={row => row.code} columns={[
            { label: 'Thông báo', render: row => <NoticeLink row={row} sources /> }, { label: 'Lý do', render: findReason },
          ]} />
        </details>
      </section>
      {candidates.length > 0 && <section className="panel"><h2>Dòng nguồn</h2>
        <RecordTable key={query} title="Giá trúng theo bản lưu" items={candidates} rowKey={row => row.code} columns={[
          { label: 'Thông báo', render: row => <NoticeLink row={row} sources /> },
          { label: 'Giá trúng', render: row => formatPrice(row.award_price, row.award_price_unit) },
          { label: 'Ngày kết quả', render: row => row.award_decided_on ? formatTime(row.award_decided_on) : 'Chưa lưu' },
          { label: 'Đưa vào tập so sánh', render: row => {
            const key = row.code + '/' + row.version
            return <label><input type="checkbox" checked={selected.includes(key)} onChange={event => {
              setSelected(event.target.checked ? [...selected, key] : selected.filter(value => value !== key))
            }} /> <span>Đã đối chiếu {row.code}</span></label>
          } },
          { label: 'Mức giảm so với giá gói', render: row => row.price_unit === 'VND' && Number(row.price) > 0
            ? new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 1 }).format((Number(row.price) - Number(row.award_price)) / Number(row.price)) : 'Thiếu mẫu số VND' },
        ]} />
      </section>}
    </div> : <Loading {...snapshot} />}
  </div>
}
