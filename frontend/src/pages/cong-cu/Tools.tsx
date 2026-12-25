import { useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '@/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { formatPrice } from '@/procurementFormat'
import { Field, RecordTable, Select, exportCsv } from '../shared/records'

type EstimateRow = {
  id: number; mode: string; name: string; unit: string; quantity: number; price: number | null; source: string; period: string; approved: boolean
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
  const draft = rows.filter(row => row.mode === mode)
  const current = draft.find(row => row.id === selected)
  const approved = draft.filter(row => row.approved && row.price !== null)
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
    setRows([...rows, { id: nextId, mode, name, unit, quantity, price: null, source: '', period: '', approved: false }])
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
    if (!source || !period || !Number.isFinite(price) || price < 0 || unit !== current.unit) {
      setError('Đơn vị mẫu phải trùng đơn vị dòng. Cần đủ giá, kỳ và căn cứ.')
      return
    }
    setRows(rows.map(row => row.id === current.id ? { ...row, price, source, period, approved: true } : row))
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

  return <div className="records-page">
    <section className="panel">
      <Select label="Công cụ" value={tab} onChange={setTab} options={ [['estimate','Dự toán'],['integration','Tích hợp']] } />
    </section>
    {tab === 'estimate' ? <>
      <section className="panel">
        <div className="panel-heading"><h2>Lập dự toán</h2><p>Giá VND theo đơn vị khai báo. Ghi thuế và chi phí đã gồm trong căn cứ.</p></div>
        <Select label="Danh mục" value={mode} options={ [['medicine','Thuốc'],['construction','Xây dựng']] } onChange={value => { setMode(value); setSelected(undefined); setError('') }} />
        <form className="filters records-filters" onSubmit={add}>
          <Field label={mode === 'medicine' ? 'Tên hoặc quy cách thuốc' : 'Mã công tác hoặc vật liệu'}><Input name="name" required maxLength={180} defaultValue={initial.get('specification') ?? ''} /></Field>
          <Field label="Đơn vị tính"><Input name="unit" required maxLength={32} defaultValue={initial.get('unit') ?? ''} /></Field>
          <Field label="Số lượng"><Input type="number" name="quantity" min="0.001" step="0.001" max="1000000000" required /></Field>
          <Button type="submit">Thêm dòng</Button>
        </form>
        {error && <p role="alert" className="failure">{error}</p>}
      </section>
      <div className="records-split">
        <section className="panel"><h2>Danh mục dự toán</h2>
          <RecordTable title="Dòng dự toán" items={draft} rowKey={row => String(row.id)} columns={[
            { label: 'Dòng', render: row => <button className="row-link" onClick={() => { setSelected(row.id); setError('') }}>{row.name}</button> },
            { label: 'Số lượng', render: row => row.quantity + ' ' + row.unit },
            { label: 'Đơn giá', render: row => row.approved ? formatPrice(row.price,'VND') : 'Chưa duyệt' },
          ]} />
          <p role="status">Tổng đã duyệt {formatPrice(total,'VND')} · {approved.length}/{draft.length} dòng.</p>
          <Button disabled={!approved.length} onClick={() => exportCsv('bidsphere-du-toan.csv', [
            ['Danh mục', mode === 'medicine' ? 'Thuốc' : 'Xây dựng', 'Số dòng đã duyệt', approved.length],
            ['Tên','Đơn vị','Số lượng','Giá đơn vị VND','Kỳ','Căn cứ','Thành tiền VND'],
            ...approved.map(row => [row.name,row.unit,row.quantity,row.price,row.period,row.source,row.quantity * Number(row.price)]),
          ])}>Xuất dòng đã duyệt</Button>
        </section>
        <section className="panel"><h2>Căn cứ giá</h2>
          {current ? <form key={current.id} className="records-list" onSubmit={approve}>
            <strong>{current.name}</strong>
            <Field label="Đơn vị của mẫu"><Input name="unit" required defaultValue={current.unit} /></Field>
            <Field label="Đơn giá (VND)"><Input type="number" name="price" min={0} step="1" max="1000000000000" required defaultValue={current.price ?? ''} /></Field>
            <Field label="Kỳ giá"><Input type="month" name="period" required defaultValue={current.period} /></Field>
            <Field label="Căn cứ và giả định thuế"><Input name="source" required maxLength={300} defaultValue={current.source} /></Field>
            <Button type="submit">Duyệt giá</Button>
            {current.approved && <Button type="button" variant="outline" onClick={() => setRows(rows.map(row => row.id === current.id ? { ...row, approved: false } : row))}>Chuyển về cần xác minh</Button>}
          </form> : <p>Chọn dòng để nhập căn cứ và duyệt giá.</p>}
        </section>
      </div>
    </> : <section className="panel">
      <div className="panel-heading"><h2>Tích hợp và tài liệu</h2></div>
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
