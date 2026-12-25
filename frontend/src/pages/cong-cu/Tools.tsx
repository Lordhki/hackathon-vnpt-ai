import { useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '@/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { formatPrice } from '@/procurementFormat'
import { Bars, Field, RecordTable, Select, exportCsv } from '../shared/records'

type EstimateRow = {
  id: number; mode: string; name: string; unit: string; quantity: number; price: number | null; source: string; period: string; approved: boolean; tax: string; sample?: string
}
const initial = new URLSearchParams(location.search)

export function Tools() {
  const [mode, setMode] = useState(initial.get('mode') === 'medicine' ? 'medicine' : 'construction')
  const [tab, setTab] = useState('estimate')
  const [rows, setRows] = useState<EstimateRow[]>([])
  const [selected, setSelected] = useState<number>()
  const [nextId, setNextId] = useState(1)
  const [error, setError] = useState('')
  const [integration, setIntegration] = useState('api')
  const [connection, setConnection] = useState('')
  const [checking, setChecking] = useState(false)
  const [needsPrice, setNeedsPrice] = useState(false)
  const draft = rows.filter(row => row.mode === mode)
  const current = draft.find(row => row.id === selected)
  const approved = draft.filter(row => row.approved && row.price !== null)
  const missing = draft.length - approved.length
  const visible = needsPrice ? draft.filter(row => !row.approved) : draft
  const chartRows = needsPrice ? [] : [...approved].sort((a, b) => b.quantity * Number(b.price) - a.quantity * Number(a.price))
  const sameTaxBasis = chartRows.length >= 2 && Boolean(chartRows[0].tax) && chartRows.every(row => row.tax === chartRows[0].tax)
  const mixedTax = new Set(approved.map(row => row.tax)).size > 1
  const total = approved.reduce((sum, row) => sum + row.quantity * Number(row.price), 0)

  function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    const name = String(values.get('name')).trim()
    const unit = String(values.get('unit')).trim()
    const quantity = Number(values.get('quantity'))
    if (!name || !unit || !Number.isFinite(quantity) || quantity <= 0) {
      setError('Nhập tên, đơn vị và số lượng dương.')
      return
    }
    setRows([...rows, { id: nextId, mode, name, unit, quantity, price: null, source: '', period: '', approved: false, tax: '', sample: mode === 'medicine' ? initial.get('sample') ?? undefined : undefined }])
    setSelected(nextId); setNextId(nextId + 1); setError('')
  }

  function approve(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!current) return
    const values = new FormData(event.currentTarget)
    const price = Number(values.get('price'))
    const source = String(values.get('source')).trim()
    const period = String(values.get('period')).trim()
    const unit = String(values.get('unit')).trim()
    const tax = String(values.get('tax') ?? '')
    if (!source || !period || !Number.isFinite(price) || price < 0 || unit !== current.unit) {
      setError('Đơn vị mẫu phải trùng đơn vị dòng. Cần đủ giá, kỳ và căn cứ.')
      return
    }
    setRows(rows.map(row => row.id === current.id ? { ...row, price, source, period, tax, approved: true } : row))
    setError('')
  }

  async function check() {
    setChecking(true); setConnection('')
    try {
      const result = await api<{ total: number }>('procurement/notices?saved_only=true&limit=1')
      setConnection('Đọc được danh mục bản lưu · ' + result.total + ' mã.')
    } catch (failure) { setConnection((failure as Error).message) }
    finally { setChecking(false) }
  }

  const taskSelect = <Select label="Công cụ" value={tab} onChange={setTab} options={ [['estimate','Dự toán'],['integration','Tích hợp']] } />
  return <div className="records-page page-density tools-page">
    {tab === 'estimate' ? <>
      <section className="panel">
        <div className="tools-heading">
          <div className="panel-heading"><h2>Lập dự toán</h2><p>Giá VND theo đơn vị khai báo.</p></div>
          {taskSelect}
        </div>
        <div className="records-actions">
          <p role="status"><strong>Tổng đã duyệt {formatPrice(total,'VND')}</strong> · {approved.length}/{draft.length} dòng.</p>
          <Button variant="outline" aria-pressed={needsPrice} onClick={() => setNeedsPrice(!needsPrice)}>{missing} dòng cần căn cứ</Button>
          {needsPrice && <Button variant="ghost" onClick={() => setNeedsPrice(false)}>Hiện tất cả</Button>}
        </div>
        {mixedTax && <p>Các dòng đã duyệt có cơ sở thuế khác nhau. Tổng là phép cộng số tiền đã nhập.</p>}
        {mode === 'medicine' && initial.has('sample') && <p>Dữ liệu mô phỏng từ Y tế · Quy cách tham khảo {initial.get('sample')}. Nhập giá và căn cứ để duyệt độc lập.</p>}
        <Select label="Danh mục" value={mode} options={ [['medicine','Thuốc'],['construction','Xây dựng']] } onChange={value => { setMode(value); setSelected(undefined); setError(''); setNeedsPrice(false) }} />
        <form className="filters records-filters" onSubmit={add}>
          <Field label={mode === 'medicine' ? 'Tên hoặc quy cách thuốc' : 'Mã công tác hoặc vật liệu'}><Input name="name" required maxLength={180} defaultValue={initial.get('specification') ?? ''} /></Field>
          <Field label="Đơn vị tính"><Input name="unit" required maxLength={32} defaultValue={initial.get('unit') ?? ''} /></Field>
          <Field label="Số lượng"><Input type="number" name="quantity" min="0.001" step="0.001" max="1000000000" required /></Field>
          <Button type="submit">Thêm dòng</Button>
        </form>
        {error && <p role="alert" className="failure">{error}</p>}
      </section>
      <div className="page-side-layout">
        <section className="panel"><h2>Danh mục dự toán</h2>
          <RecordTable key={mode + needsPrice} title="Dòng dự toán" items={visible} rowKey={row => String(row.id)} columns={[
            { label: 'Dòng', render: row => <button className="row-link" onClick={() => { setSelected(row.id); setError('') }}>{row.name}</button> },
            { label: 'Số lượng', render: row => row.quantity + ' ' + row.unit },
            { label: 'Đơn giá', render: row => row.approved ? formatPrice(row.price,'VND') : 'Chưa duyệt' },
          ]} />
          {sameTaxBasis && <><h3>Thành tiền theo dòng đã duyệt</h3>
            <Bars label="Mở căn cứ theo thành tiền" selected={current ? current.id + ' · ' + current.name : ''} format={value => formatPrice(value, 'VND')}
              values={chartRows.map(row => [row.id + ' · ' + row.name, row.quantity * Number(row.price)])}
              onSelect={value => { setSelected(value ? Number(value.split(' · ')[0]) : undefined); if (value) requestAnimationFrame(() => document.getElementById('estimate-source')?.focus()) }} />
          </>}
          <Button disabled={!approved.length} onClick={() => exportCsv('bidsphere-du-toan.csv', [
            ['Danh mục', mode === 'medicine' ? 'Thuốc' : 'Xây dựng', 'Số dòng đã duyệt', approved.length],
            ['Tên','Đơn vị','Số lượng','Giá đơn vị VND','Kỳ','Căn cứ','Cơ sở thuế','Quy cách tham khảo','Thành tiền VND'],
            ...approved.map(row => [row.name,row.unit,row.quantity,row.price,row.period,row.source,row.tax,row.sample ? 'Dữ liệu mô phỏng · ' + row.sample : '',row.quantity * Number(row.price)]),
          ])}>Xuất dòng đã duyệt</Button>
        </section>
        {current && <section className="panel" id="estimate-source" tabIndex={-1}><h2>Căn cứ giá</h2>
          <form key={current.id} className="records-list" onSubmit={approve}>
            <strong>{current.name}</strong>
            <Field label="Đơn vị của mẫu"><Input name="unit" required defaultValue={current.unit} /></Field>
            <Field label="Đơn giá (VND)"><Input type="number" name="price" min={0} step="1" max="1000000000000" required defaultValue={current.price ?? ''} /></Field>
            <Field label="Kỳ giá"><Input type="month" name="period" required defaultValue={current.period} /></Field>
            <Field label="Cơ sở thuế"><select name="tax" defaultValue={current.tax}>
              <option value="">Chưa xác định</option><option>Đã gồm thuế</option><option>Chưa gồm thuế</option>
            </select></Field>
            <Field label="Căn cứ và giả định thuế"><Input name="source" required maxLength={300} defaultValue={current.source} /></Field>
            <Button type="submit">Duyệt giá</Button>
            {current.approved && <Button type="button" variant="outline" onClick={() => setRows(rows.map(row => row.id === current.id ? { ...row, approved: false } : row))}>Chuyển về cần xác minh</Button>}
          </form>
        </section>}
      </div>
    </> : <section className="panel">
      <div className="tools-heading">
        <div className="panel-heading"><h2>Tích hợp và tài liệu</h2></div>
        {taskSelect}
      </div>
      <Select label="Cách tích hợp" value={integration} onChange={value => { setIntegration(value); setConnection('') }} options={ [['api','API'],['browser','Tiện ích trình duyệt'],['mcp','MCP']] } />
      {integration === 'api' ? <>
        <h3>Danh mục có bản lưu</h3>
        <p>Mỗi dòng gồm mã và phiên bản. Lỗi 422 báo bộ lọc không hợp lệ. Chi tiết theo mã/bản trả 404 khi chưa có bản lưu.</p>
        <p><code>GET /api/procurement/notices?saved_only=true&amp;limit=1</code></p>
        <Button onClick={check} disabled={checking}>{checking ? 'Đang kiểm…' : 'Kiểm tra đọc danh mục'}</Button>
        {connection && <p role="status">{connection}</p>}
      </> : <p>{integration === 'browser' ? 'Chưa có tiện ích được cấu hình cho bản này. Có thể tìm mã gói tại Cơ hội.'
        : 'Chưa có dịch vụ MCP và quyền quản lý kết nối được cấu hình cho workspace.'}</p>}
    </section>}
  </div>
}
