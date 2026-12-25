import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from '@/api'
import { jsonRequest, useBidData } from '@/bidApi'
import { formatPrice } from '@/procurementFormat'
import { Pending } from '@/BidWorkspace'

export type Profile = {
  name: string; focus: string; revenue_vnd: number | null; similar_vnd: number | null
  personnel: string; documents: string; revision: string
}

export function Capability() {
  const initial = useBidData<Profile>('bid-workspace/profile')
  if (!initial.data) return <Pending {...initial} />
  return <ProfileForm initial={initial.data} loadLatest={initial.retry} />
}

function ProfileForm({ initial, loadLatest }: { initial: Profile; loadLatest: () => void }) {
  const [draft, setDraft] = useState(initial)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState('')
  const [baseline, setBaseline] = useState(initial)
  const [inspectingRevision, setInspectingRevision] = useState(false)
  const dirty = (Object.keys(draft) as (keyof Profile)[]).some(key => draft[key] !== baseline[key])
  useEffect(() => {
    if (!dirty) return
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = '' }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])
  function change(fields: Partial<Profile>) {
    setDraft({ ...draft, ...fields })
    setSaved(false)
  }
  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError('')
    setInspectingRevision(false)
    try {
      const profile = await api<Profile>('bid-workspace/profile', jsonRequest('PUT', draft))
      setDraft(profile)
      setBaseline(profile)
      setSaved(true)
    } catch (failure) { setError((failure as Error).message) }
    finally { setSaving(false) }
  }

  return <form className="bid-profile page-density capability-page" onSubmit={submit}>
    <header className="panel panel-heading"><h2>Năng lực dùng chung của đội</h2>
      <dl className="records-readout">
        <div><dt><a className="row-link" href="#revenue">Doanh thu</a></dt><dd>{draft.revenue_vnd == null ? 'Chưa khai' : formatPrice(draft.revenue_vnd, 'VND')}</dd></div>
        <div><dt><a className="row-link" href="#contract">Hợp đồng tương tự</a></dt><dd>{draft.similar_vnd == null ? 'Chưa khai' : formatPrice(draft.similar_vnd, 'VND')}</dd></div>
        <div><dt><a className="row-link" href="#personnel">Nhân sự</a></dt><dd>{draft.personnel.trim() ? 'Đã khai' : 'Chưa khai'}</dd></div>
      </dl>
      <p>Ghi kỳ doanh thu và nguồn chứng từ trong phần minh chứng.</p>
    </header>
    <div className="bid-split-layout">
      <fieldset disabled={saving} className="panel bid-profile-fields">
        <h3 className="bid-subhead">Thông tin và giá trị khai báo</h3>
        <label className="filter-field">Doanh nghiệp<Input value={draft.name} maxLength={150}
          onChange={event => change({ name: event.target.value })} /></label>
        <label className="filter-field">Sản phẩm hoặc lĩnh vực quan tâm<Input value={draft.focus} maxLength={200}
          placeholder="Ví dụ: máy chủ" onChange={event => change({ focus: event.target.value })} /></label>
        {([['revenue_vnd', 'Doanh thu bình quân (VND)'], ['similar_vnd', 'Giá trị hợp đồng tương tự (VND)']] as const).map(([key, label]) =>
          <label className="filter-field" key={key}>{label}<Input id={key === 'revenue_vnd' ? 'revenue' : 'contract'} type="number" min={0} max={10 ** 15} step={1} value={draft[key] ?? ''}
            onChange={event => change({ [key]: event.target.value === '' ? null : Number(event.target.value) })} /></label>)}
        <label className="filter-field">Nhân sự và lịch huy động<textarea id="personnel" rows={4} value={draft.personnel} maxLength={4000}
          onChange={event => change({ personnel: event.target.value })} /></label>
      </fieldset>
      <fieldset disabled={saving} className="panel bid-profile-fields">
        <h3 className="bid-subhead">Ghi chú minh chứng</h3>
        <p>Ghi số hợp đồng, kỳ doanh thu và hiệu lực chứng từ để người rà đối chiếu.</p>
        <label className="filter-field">Minh chứng, kỳ và hiệu lực<textarea id="documents" rows={4} value={draft.documents} maxLength={4000}
          onChange={event => change({ documents: event.target.value })} /></label>
      </fieldset>
    </div>
    {error && <div className="failure" role="alert">{error} <Button type="button" variant="outline" onClick={() => setInspectingRevision(true)}>Tải lại hồ sơ</Button>
      {inspectingRevision && <div className="actions bid-action-row">
        <span>Tải lại sẽ bỏ nội dung chưa lưu.</span>
        <Button type="button" variant="outline" onClick={loadLatest}>Bỏ bản sửa và tải lại</Button>
        <Button type="button" variant="ghost" onClick={() => setInspectingRevision(false)}>Tiếp tục sửa</Button>
      </div>}</div>}
    <div className="actions"><Button type="submit" disabled={saving || !dirty}>{saving ? 'Đang lưu…' : 'Lưu cập nhật'}</Button>
      {saved && <span role="status">Đã lưu hồ sơ năng lực.</span>}
      {dirty && <span>Thay đổi chưa lưu</span>}</div>
  </form>
}
