import { useState } from 'react'
import { ArrowUpRight, CalendarClock, ClipboardList, HeartPulse, ListChecks } from 'lucide-react'
import { Bars, day, money, NoticeLink, Pending, Section, useRound } from './components'
import { OverviewSource, sourceUrl } from './OverviewSource'
import type { Tender } from './components'
type Point = { month: string; count: number; budget: number }
type Overview = {
  as_of: string
  start: string
  days: number
  new: number
  matches: number
  medical: number
  volume: number
  models: number
  assets: number
  sectors: { sector: string; count: number; budget: number }[]
  trend: Point[]
  due: Tender[]
}
function Trend({ points, days }: { points: Point[]; days: number }) {
  const [selected, setSelected] = useState<string>()
  const point = points.find((p) => p.month === selected) ?? points.at(-1)
  if (!point) return <p>Chưa có dữ liệu theo tháng.</p>
  const max = Math.max(1, ...points.map((p) => p.budget))
  const x = (i: number) => 16 + (i * 568) / Math.max(1, points.length - 1),
    y = (value: number) => 142 - (116 * value) / max
  const line = points.map((p, i) => (i ? 'L' : 'M') + x(i) + ',' + y(p.budget)).join(' ')
  return (
    <>
      <div className="r2-trend-reading">
        <strong>{money(point.budget)}</strong>
        <span>
          {point.count} hồ sơ · {point.month.split('-').reverse().join('/')}
        </span>
        <a href={sourceUrl(days, 'month', { month: point.month })}>Xem hồ sơ tháng này ↗</a>
      </div>
      <svg
        className="r2-trend"
        viewBox="0 0 600 154"
        role="img"
        aria-label="Tổng dự toán hồ sơ đăng từng tháng trong 12 tháng"
      >
        {[26, 84, 142].map((h) => (
          <line key={h} x1="8" x2="592" y1={h} y2={h} className="r2-gridline" />
        ))}
        <path d={line + ' L' + x(points.length - 1) + ',142 L16,142 Z'} className="r2-fill" />
        <path d={line} className="r2-stroke" />
        {points.map((p, i) => (
          <circle
            key={p.month}
            cx={x(i)}
            cy={y(p.budget)}
            r={p === point ? 5 : 3}
            onMouseEnter={() => setSelected(p.month)}
          />
        ))}
      </svg>
      <div className="r2-months" aria-label="Chọn tháng">
        {points.map((p) => (
          <button
            key={p.month}
            aria-label={'Tháng ' + p.month}
            aria-pressed={p === point}
            onClick={() => setSelected(p.month)}
          >
            {p.month.slice(-2)}
          </button>
        ))}
      </div>
    </>
  )
}
export function OverviewPage() {
  const params = new URLSearchParams(location.search)
  const days = [1, 7, 30, 90].includes(Number(params.get('days'))) ? Number(params.get('days')) : 30
  const state = useRound<Overview>('overview?days=' + days),
    d = state.data
  if (!d) return <Pending {...state} />
  const next = new Date(d.as_of + 'T12:00:00Z')
  next.setUTCDate(next.getUTCDate() + 7)
  const dueHref = sourceUrl(days, 'due')
  const metrics = [
    {
      label: 'HSMT mới',
      value: d.new,
      icon: ClipboardList,
      href: sourceUrl(days, 'new'),
      hint: 'Theo ngày đăng',
    },
    {
      label: 'Gợi ý cho đội',
      value: d.matches,
      icon: ListChecks,
      href: sourceUrl(days, 'matches'),
      hint: 'Gói mở cùng ngành',
    },
    {
      label: 'Hồ sơ y tế mới',
      value: d.medical,
      icon: HeartPulse,
      href: sourceUrl(days, 'medical'),
      hint: 'Trong kỳ đang chọn',
    },
    {
      label: 'Sắp đóng thầu',
      value: d.due.length,
      icon: CalendarClock,
      href: dueHref,
      hint: 'Trong 7 ngày tới',
    },
  ]
  return (
    <div className="r2-page">
      <div className="r2-intro">
        <div>
          <p className="r2-date">Dữ liệu mô phỏng · {day(d.as_of)}</p>
          <h2>Toàn cảnh đấu thầu</h2>
          <p>
            Theo dõi dòng cơ hội mới, các gói phù hợp với năng lực của đội và những hạn đóng thầu cần ưu
            tiên.
          </p>
        </div>
        <label className="filter-field">
          Kỳ quan sát
          <select value={days} onChange={(e) => location.assign('/tong-quan?days=' + e.target.value)}>
            <option value="1">Hôm nay</option>
            <option value="7">7 ngày qua</option>
            <option value="30">30 ngày qua</option>
            <option value="90">90 ngày qua</option>
          </select>
        </label>
      </div>
      <div className="r2-metrics">
        {metrics.map((m) => (
          <a key={m.label} href={m.href}>
            <div>
              <m.icon size={18} />
              {m.label}
              <ArrowUpRight className="r2-exit" size={14} />
            </div>
            <strong>{m.value}</strong>
            <small>{m.hint}</small>
          </a>
        ))}
      </div>
      <div className="r2-split">
        <Section
          title="Giá trị mời thầu theo tháng"
          aside={<span className="r2-muted">12 tháng · VND</span>}
        >
          <Trend points={d.trend} days={days} />
        </Section>
        <Section title="Hồ sơ mới theo lĩnh vực" aside={<small>{days} ngày</small>}>
          <Bars
            rows={d.sectors.map((r) => ({
              label: r.sector,
              value: r.count,
              href: sourceUrl(days, 'sector', { sector: r.sector }),
            }))}
          />
        </Section>
      </div>
      <div className="r2-split">
        <Section title="Hạn đóng thầu gần nhất" aside={<a href={dueHref}>Xem tất cả ↗</a>}>
          {d.due.slice(0, 4).map((r) => (
            <div className="r2-line" key={r.code}>
              <div>
                <small>
                  {r.code} · {r.province}
                </small>
                <NoticeLink row={r} />
              </div>
              <strong>{day(r.closes)}</strong>
            </div>
          ))}
        </Section>
        <Section title="Dữ liệu chuyên ngành">
          <a className="r2-line" href={sourceUrl(days, 'models')}>
            <span>Model và mặt hàng</span>
            <strong>{d.models} ↗</strong>
          </a>
          <a className="r2-line" href={sourceUrl(days, 'assets')}>
            <span>Tài sản đấu giá</span>
            <strong>{d.assets} ↗</strong>
          </a>
          <a className="r2-line" href="/phan-tich/gia-tham-chieu">
            <span>Tra dải giá để lập dự toán</span>
            <ArrowUpRight size={16} />
          </a>
        </Section>
      </div>
      <OverviewSource
        view={params.get('view') || ''}
        days={days}
        start={d.start}
        end={next.toISOString().slice(0, 10)}
        params={params}
      />
    </div>
  )
}
