import { ArrowUpRight, CalendarDays, ClipboardCheck } from 'lucide-react'
import { useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { noticeUrl } from '@/routes'
import { formatPrice, formatTime, noticeTime } from '@/procurementFormat'

const decisionLabels = {
  winner: 'Nhà thầu trúng', price: 'Giá trúng thầu', duration: 'Thời gian thực hiện hợp đồng',
  contract: 'Loại hợp đồng', project: 'Công trình', location: 'Địa điểm thực hiện',
  investor: 'Chủ đầu tư', funding: 'Nguồn vốn',
} as const

type DecisionKey = keyof typeof decisionLabels
type DecisionExcerpt = { item_key: string; fields: { key: DecisionKey; value: string | number; page: number }[] }

export type NoticeInsights = {
  published_at: string | null
  opened_at: string | null
  scheduled_open_at: string | null
  canceled_at: string | null
  award_decided_on: string | null
  award_canceled_at: string | null
  plan_no: string | null
  bid_no: string | null
  investor_code: string | null
  procuring_entity_code: string | null
  is_multi_lot: number | null
  locations: [string | null, string | null][]
  award_winners: string[]
  award_winner_codes: string[]
  award_price: number | string | null
  award_price_unit: string | null
  decision_excerpt: DecisionExcerpt | null
}

type NoticeFacts = Partial<NoticeInsights> & {
  published_on: string; closes_at: string | null; award_published_at: string | null; has_award: number | null
  procuring_entity: string | null; investor_name: string | null; province: string | null
  sector: string; bid_form: string | null; price: string | number | null; price_unit: string | null
}

const pricePercent = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 1 })

function AwardPriceChart({ notice }: { notice: NoticeFacts }) {
  const [asPercent, setAsPercent] = useState(false)
  const budget = Number(notice.price)
  const award = Number(notice.award_price)
  const unit = notice.price_unit
  if (notice.award_canceled_at || notice.is_multi_lot !== 0 || !unit || unit !== notice.award_price_unit || notice.award_price == null
    || notice.award_price === '' || !Number.isFinite(budget) || !Number.isFinite(award) || budget <= 0 || award < 0) return null

  const max = Math.max(budget, award)
  const difference = award - budget
  const label = (amount: number) => asPercent ? pricePercent.format(amount / budget) : formatPrice(amount, unit)
  const items = [{ name: 'Giá gói thầu', amount: budget }, { name: 'Giá trúng thầu', amount: award }]
  return <figure className="notice-price-chart">
    <figcaption className="notice-price-heading">
      <h3>So sánh giá gói và giá trúng thầu</h3>
      <Button variant="outline" size="sm" aria-pressed={asPercent} onClick={() => setAsPercent(value => !value)}>% giá gói</Button>
    </figcaption>
    <ul>
      {items.map(({ name, amount }) => <li key={name}>
        <div className="procurement-bar-label"><span>{name}</span><strong>{label(amount)}</strong></div>
        <div className="procurement-track" aria-hidden="true"><span style={{ width: `${amount / max * 100}%` }} /></div>
      </li>)}
    </ul>
    <div className="procurement-scale" aria-hidden="true"><span>{asPercent ? '0%' : '0'}</span><span>{label(max)}</span></div>
    <p>{difference ? `Giá trúng ${difference > 0 ? 'cao' : 'thấp'} hơn giá gói ${formatPrice(Math.abs(difference), unit)} (${pricePercent.format(Math.abs(difference) / budget)}).`
      : 'Giá trúng bằng giá gói thầu.'}</p>
  </figure>
}

export function NoticeTimeline({ notice, officialUrl, versions = [], code }: {
  notice: NoticeFacts; officialUrl?: string | null; versions?: { version: string; collected_at: string }[]; code?: string
}) {
  const events = [
    { label: 'Đăng thông báo', date: notice.published_at || notice.published_on },
    { label: 'Đóng thầu', date: notice.closes_at },
    { label: notice.opened_at ? 'Mở thầu' : 'Lịch mở thầu', date: notice.opened_at || notice.scheduled_open_at },
    { label: 'Phê duyệt kết quả', date: notice.award_decided_on?.slice(0, 10), result: true },
    { label: 'Công bố kết quả', date: notice.award_published_at, result: true },
    { label: 'Hủy thầu', date: notice.canceled_at },
    { label: 'Hủy kết quả', date: notice.award_canceled_at, result: true },
    ...versions.filter(() => versions.length > 1).map(version => ({
      label: 'Lưu phiên bản ' + version.version, date: version.collected_at && version.collected_at.replace(' ', 'T') + 'Z',
      href: code ? noticeUrl(code, version.version) : undefined,
    })),
  ].flatMap(event => {
    if (!event.date) return []
    const timestamp = noticeTime(event.date)
    return Number.isNaN(timestamp) ? [] : [{ ...event, date: event.date, timestamp }]
  }).sort((a, b) => a.timestamp - b.timestamp)

  return <section className="panel notice-timeline" aria-labelledby="notice-timeline">
    <div className="panel-heading notice-heading"><CalendarDays size={19} aria-hidden="true" /><div>
      <h2 id="notice-timeline">Các mốc của gói thầu</h2><p>Hiển thị theo thời điểm ghi nhận, giờ Việt Nam.</p>
    </div></div>
    {events.length > 0 ? <ol className="notice-events">
      {events.map(event => <li key={event.label} data-result={('result' in event && event.result) || undefined}>
        <strong>{'href' in event && event.href ? <a className="row-link" href={event.href}>{event.label}</a>
          : officialUrl && (event.label === 'Đăng thông báo' || event.label === 'Đóng thầu' || event.label === 'Mở thầu' || event.label === 'Lịch mở thầu')
            ? <a className="row-link" href={officialUrl} target="_blank" rel="noreferrer">{event.label}</a> : event.label}</strong><time dateTime={event.date.length === 10 ? event.date : new Date(event.timestamp).toISOString()}>{formatTime(event.date)}</time>
      </li>)}
    </ol> : <p className="empty">Bản lưu chưa có mốc thời gian.</p>}
  </section>
}

export function NoticeFactsPanel({ notice, price, children }: {
  notice: NoticeFacts & { is_online: number | null }; price: string; children?: ReactNode
}) {
  const location = notice.locations?.length ? notice.locations.map(parts => parts.filter(Boolean).join(', ')).join(' · ') : notice.province
  const facts = [
    ['Bên mời thầu', notice.procuring_entity],
    ['Mã bên mời thầu', notice.procuring_entity_code, 'buyer'],
    ['Chủ đầu tư', notice.investor_name],
    ['Mã chủ đầu tư', notice.investor_code, 'investor'],
    ['Địa bàn', location],
    ['Hình thức lựa chọn', notice.bid_form],
    ['Mã kế hoạch lựa chọn nhà thầu', notice.plan_no],
    ['Mã gói thầu', notice.bid_no],
    ['Phân chia theo lô', notice.is_multi_lot === 1 ? 'Có chia lô' : notice.is_multi_lot === 0 ? 'Một gói, không chia lô' : null],
  ].filter(([, value]) => value)
  return <section className="panel notice-meta" aria-labelledby="notice-meta">
    <div className="panel-heading"><h2 id="notice-meta">Thông tin gói thầu</h2></div>
    <dl className="notice-essentials">
      <div><dt>Hạn đóng thầu</dt><dd>{notice.closes_at ? formatTime(notice.closes_at) : 'Chưa có dữ liệu'}</dd></div>
      <div><dt>Giá gói thầu</dt><dd>{price}</dd></div>
      {notice.is_online != null && <div><dt>Phương thức tham dự</dt><dd>{notice.is_online === 1 ? 'Qua mạng' : 'Không qua mạng'}</dd></div>}
    </dl>
    <dl className="notice-facts">
      {facts.map(([label, value, filter]) => <div key={label}><dt>{label}</dt><dd>
        {filter && value ? <a className="row-link" href={`/phan-tich/to-chuc?${new URLSearchParams({ role: filter, code: value })}`}>{value}</a> : value}
      </dd></div>)}
    </dl>
    {children}
  </section>
}

export function NoticeAward({ notice, path, hasDecision, showDocuments }: {
  notice: NoticeFacts; path: string; hasDecision: boolean; showDocuments: () => void
}) {
  const excerpt = notice.decision_excerpt
  const winner = notice.award_winners?.join(' · ')
  const price = notice.award_price != null && notice.award_price_unit ? formatPrice(notice.award_price, notice.award_price_unit) : null
  const hasResult = notice.has_award === 1 || notice.award_published_at || winner || price || hasDecision
  const excerptFields = excerpt && Object.keys(decisionLabels).flatMap(key => excerpt.fields.filter(field => field.key === key))
  return <section className="panel notice-meta notice-award" aria-labelledby="notice-award">
    <div className="panel-heading notice-heading"><ClipboardCheck size={19} aria-hidden="true" /><div>
      <h2 id="notice-award">Kết quả lựa chọn nhà thầu</h2>
      <p>{notice.award_canceled_at ? 'Đã ghi nhận hủy kết quả' : notice.award_published_at ? 'Đã công bố kết quả'
        : hasDecision ? 'Có quyết định phê duyệt kết quả' : hasResult ? 'Đã ghi nhận kết quả' : 'Bản thu thập chưa có kết quả lựa chọn.'}</p>
    </div></div>
    {(winner || price) && <dl className="notice-facts">
      {winner && <div><dt>Nhà thầu trúng</dt><dd>{winner}</dd></div>}
      {price && <div><dt>Giá trúng thầu</dt><dd>{price}</dd></div>}
      {notice.award_winner_codes?.map(code => <div key={code}><dt>Mã nhà thầu trúng</dt><dd>
        <a className="row-link" href={`/phan-tich/to-chuc?${new URLSearchParams({ role: 'contractor', code })}`}>{code}</a>
      </dd></div>)}
    </dl>}
    <AwardPriceChart notice={notice} />
    {excerpt && excerptFields?.length ? <div className="notice-decision">
      <h3>Thông tin trích từ quyết định</h3>
      <dl className="notice-facts">
        {excerptFields.map(({ key, value, page }) => <div key={key} className={key === 'winner' || key === 'project' || key === 'funding' ? 'notice-wide-fact' : undefined}>
          <dt>{decisionLabels[key]} <a className="row-link notice-page-link" href={`/api/${path}/materials/${encodeURIComponent(excerpt.item_key)}/file?saved_only=true#page=${page}`}
            target="_blank" rel="noreferrer" aria-label={`Mở trang ${page} của quyết định, mục ${decisionLabels[key]}`}>Trang {page} <ArrowUpRight size={12} aria-hidden="true" /></a></dt>
          <dd>{key === 'price' ? formatPrice(value, 'VND') : value}</dd>
        </div>)}
      </dl>
    </div> : hasDecision && !winner && !price && <button type="button" className="row-link" onClick={showDocuments}>Xem quyết định trong phần hồ sơ và tài liệu</button>}
  </section>
}
