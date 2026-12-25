import { useState } from 'react'
import { Input } from '@/components/ui/input'
import { formatPrice, formatTime } from '@/procurementFormat'
import { Field, Loading, NoticeLink, RecordTable, Scope, SearchFilters, Select, loadDetailed, useRecords } from '../shared/records'

const modes = [['plan', 'Kế hoạch đã liên kết'], ['opening', 'Mở thầu'], ['award', 'Kết quả lựa chọn'], ['prequalification', 'Sơ tuyển']] as const

export function RelatedRecords() {
  const initial = new URLSearchParams(location.search)
  const [mode, setMode] = useState(initial.get('mode') ?? 'plan')
  const [plan, setPlan] = useState(initial.get('plan') ?? '')
  const [query, setQuery] = useState('')
  const data = useRecords(mode === 'prequalification' ? null : query, loadDetailed)
  const details = data.data?.rows ?? []
  const filtered = details.filter(row => mode === 'plan'
    ? row.plan_no && row.plan_no.toLowerCase().includes(plan.trim().toLowerCase())
    : mode === 'opening' ? row.opened_at : row.has_award === 1 || row.award_decided_on || row.award_canceled_at)
  return <div className="records-page">
    <section className="panel">
      <div className="panel-heading"><h2>Tra cứu hồ sơ và kết quả</h2></div>
      <Select label="Loại hồ sơ" value={mode} onChange={setMode} options={modes} />
      {mode !== 'prequalification' && <SearchFilters initial={query} onSearch={setQuery} />}
      {mode === 'plan' && <Field label="Mã KHLCNT"><Input value={plan} onChange={event => setPlan(event.target.value)} /></Field>}
    </section>
    {mode === 'prequalification' ? <section className="panel"><h2>Hồ sơ sơ tuyển</h2><p>Chưa có nguồn riêng để đối chiếu mời, mở và kết quả sơ tuyển.</p></section>
    : data.data ? <section className="panel">
      <Scope total={data.data.total} seen={details.length} asOf={data.data.asOf} />
      <p>{filtered.length} mã khớp · {mode === 'plan' ? 'Thông báo đã nối được với mã kế hoạch. Gói chưa phát hành TBMT cần danh mục KHLCNT riêng.'
        : mode === 'opening' ? 'Mốc mở thầu đã ghi nhận. Giá dự và lượt dự cần nguồn biên bản tương ứng.'
        : 'Hiển thị giá trúng và mốc kết quả ở cấp bản lưu.'}</p>
      {(data.data.failed > 0 || data.data.limited) && <p role="status">Một số chi tiết nằm ngoài giới hạn đọc hoặc tải lỗi. <button className="row-link" onClick={data.retry}>Thử lại</button></p>}
      <RecordTable key={mode + plan + query} title="Hồ sơ khớp bộ lọc" items={filtered} rowKey={row => row.code} columns={[
        { label: 'Thông báo', render: row => <NoticeLink row={row} sources={mode !== 'plan'} /> },
        { label: mode === 'plan' ? 'KHLCNT' : 'Mốc', render: row => {
          const date = mode === 'opening' ? row.opened_at : row.award_decided_on ?? row.award_published_at
          return mode === 'plan' ? row.plan_no : date ? formatTime(date) : 'Chưa lưu'
        } },
        { label: mode === 'award' ? 'Giá trúng' : 'Chủ đầu tư', render: row => mode === 'award'
          ? row.award_canceled_at ? 'Đã hủy kết quả' : formatPrice(row.award_price, row.award_price_unit)
          : row.investor_name ?? 'Chưa lưu' },
      ]} />
    </section> : <Loading {...data} />}
  </div>
}
