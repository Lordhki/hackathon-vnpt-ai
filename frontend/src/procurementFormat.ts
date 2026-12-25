const integerFormat = new Intl.NumberFormat('vi-VN')
export const count = (value: number) => integerFormat.format(value)
export const formatDate = (value: string) => value.slice(0, 10).split('-').reverse().join('/')

const localDateTime = new Intl.DateTimeFormat('vi-VN', {
  day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Ho_Chi_Minh',
})
const priceFormat = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 })

export function noticeTime(value: string) {
  const local = value.replace(' ', 'T')
  return Date.parse(/[zZ]$|[+-]\d{2}:?\d{2}$/.test(local) ? local :
    (local.length === 10 ? `${local}T00:00:00+07:00` : `${local}+07:00`))
}

export function formatTime(value: string) {
  const timestamp = noticeTime(value)
  if (Number.isNaN(timestamp)) return 'Chưa có dữ liệu'
  return value.length === 10 ? formatDate(value) : localDateTime.format(timestamp)
}

export function formatPrice(price: number | string | null, unit: string | null) {
  if (price == null || price === '' || !unit || !Number.isFinite(Number(price))) return 'Chưa có dữ liệu'
  return priceFormat.format(Number(price)) + (unit === 'VND' ? ' ₫' : ' ' + unit)
}

export function formatCompactVnd(value: number | string | null, unit: string | null = 'VND', digits = 2) {
  if (unit !== 'VND' || value == null || value === '' || !Number.isFinite(Number(value))) return formatPrice(value, unit)
  const amount = Number(value)
  const scale = Math.abs(amount) >= 1e9 ? 1e9 : Math.abs(amount) >= 1e6 ? 1e6 : 0
  if (!scale) return formatPrice(value, unit)
  const formatter = digits === 2 ? priceFormat : new Intl.NumberFormat('vi-VN', { maximumFractionDigits: digits })
  return formatter.format(amount / scale) + (scale === 1e9 ? ' tỷ ₫' : ' triệu ₫')
}
