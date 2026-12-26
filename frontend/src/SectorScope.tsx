import { useState } from 'react'

export function SectorScope({ sectors, focus }: { sectors: string[]; focus: string }) {
  const [scope, setScope] = useState('profile')
  return <div>
    <div className="filters">
      <label className="filter-field">Phạm vi ngành
        <select name="scope" value={scope} onChange={e => setScope(e.target.value)}>
          <option value="profile">Theo hồ sơ</option>
          <option value="selected">Chọn ngành</option>
          <option value="all">Khám phá tất cả</option>
        </select>
      </label>
    </div>
    {scope === 'profile' && <small>Khớp tên ngành trong hồ sơ · {focus || 'Chưa khai ngành'}. Nếu hồ sơ ghi nhiều lĩnh vực, dùng Chọn ngành.</small>}
    {scope === 'selected' && <div className="actions">{sectors.map(s =>
      <label key={s}><input type="checkbox" name="sectors" value={s} /> {s}</label>)}</div>}
    {scope === 'all' && <small>Khám phá cả gói ngoài ngành. Đội cần tự kiểm tra phạm vi kinh doanh.</small>}
  </div>
}

export function readScope(form: FormData) {
  const scope = form.get('scope')
  const sectors = form.getAll('sectors')
  if (scope === 'selected' && !sectors.length) throw new Error('Chọn ít nhất một ngành.')
  return { scope, sectors }
}
