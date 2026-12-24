// Tác giả: Phạm Đức Khoa
// Id: 24149170
// Lần truy cập cuối: 17/12/2026
// Nội dung: Tùy chỉnh và lưu hai lớp nền của frontend

const orange = '#f97316'
export const defaultGradient = {
  enabled: true, animate: true, interactive: true, startColor: orange, endColor: orange,
  pointerColor: orange, colors: [orange, orange, orange],
  intensity: 1, speed: 1, size: 100, blur: 0, blend: 'normal',
}

const ether = {
  intensity: 1, mouseForce: 9, cursorSize: 100, persistence: 0.75, viscosity: 0,
  resolution: 0.32, autoSpeed: 0.5, autoIntensity: 2.2,
}

export const liquidPresets = {
  ether,
  soft: { ...ether, intensity: 0.7, mouseForce: 6, cursorSize: 140, viscosity: 0.35, autoSpeed: 0.3, autoIntensity: 1.3 },
  vivid: { ...ether, intensity: 1.35, mouseForce: 16, cursorSize: 85, persistence: 0.85, resolution: 0.5, autoSpeed: 0.65, autoIntensity: 3 },
}

export const defaultLiquid = {
  ...ether, colors: [orange, orange, orange], enabled: true, opacity: 100, autoDemo: true,
  autoResumeDelay: 1000, clickBurst: false, bounceEdges: false, intro: false, lightMode: 'auto',
}

export type GradientSettings = typeof defaultGradient
export type LiquidSettings = typeof defaultLiquid
export type BackgroundSettings = { gradient: GradientSettings; liquid: LiquidSettings }

export const gradientBlends = { normal: 'Bình thường', screen: 'Làm sáng', multiply: 'Nhân màu', 'soft-light': 'Ánh sáng dịu' }
export const liquidLightModes = { auto: 'Theo giao diện', light: 'Bật', dark: 'Tắt' }
export const gradientPaletteLimit = 5
export const liquidPaletteLimit = 8
export const gradientRanges = {
  intensity: { label: 'Cường độ', min: 0, max: 2, step: 0.05 },
  speed: { label: 'Tốc độ', min: 0.1, max: 3, step: 0.05, unit: '×' },
  size: { label: 'Kích thước quầng', min: 30, max: 150, step: 5, unit: '%' },
  blur: { label: 'Độ mờ', min: 0, max: 25, step: 1, unit: ' px' },
}
export const liquidRanges = {
  intensity: { label: 'Cường độ', min: 0, max: 2, step: 0.05 },
  mouseForce: { label: 'Lực chuột', min: 0, max: 60, step: 1 },
  cursorSize: { label: 'Kích thước con trỏ', min: 10, max: 300, step: 1, unit: ' px' },
  persistence: { label: 'Độ lưu vệt', min: 0, max: 1, step: 0.01 },
  viscosity: { label: 'Độ nhớt', min: 0, max: 1, step: 0.01 },
  resolution: { label: 'Độ phân giải', min: 0.1, max: 1, step: 0.01 },
  autoSpeed: { label: 'Tốc độ tự chạy', min: 0, max: 2, step: 0.05 },
  autoIntensity: { label: 'Cường độ tự chạy', min: 0, max: 4, step: 0.1 },
  autoResumeDelay: { label: 'Thời gian tự chạy lại', min: 0, max: 5000, step: 100, unit: ' ms' },
  opacity: { label: 'Độ phủ lớp chất lỏng', min: 0, max: 100, step: 5, unit: '%' },
}

const isColor = (value: unknown): value is string => typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)
const oneOf = (value: unknown, options: Record<string, string>, fallback: string) =>
  typeof value === 'string' && Object.hasOwn(options, value) ? value : fallback
const record = (value: unknown): Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : {}

function restore<T extends Record<string, string | number | boolean | string[]>>(
  value: unknown, defaults: T, ranges: Partial<Record<keyof T, { min: number; max: number }>>, paletteLimit: number,
): T {
  const saved = record(value)
  const result = { ...defaults }
  for (const key of Object.keys(defaults) as (keyof T)[]) {
    const stored = saved[String(key)]
    const initial = defaults[key]
    const range = ranges[key]
    if (Array.isArray(initial) && Array.isArray(stored)) {
      const colors = stored.filter(isColor).slice(0, paletteLimit)
      if (colors.length) result[key] = colors as T[typeof key]
    } else if (range && typeof stored === 'number' && Number.isFinite(stored)) {
      result[key] = Math.min(range.max, Math.max(range.min, stored)) as T[typeof key]
    } else if ((typeof initial === 'boolean' && typeof stored === 'boolean') || (isColor(initial) && isColor(stored))) {
      result[key] = stored as T[typeof key]
    }
  }
  return result
}

const storageKey = 'dsa-ticket-background-settings-v1'

export function readBackgroundSettings(): BackgroundSettings {
  try {
    const previous = localStorage.getItem('dsa-ticket-background-color')
    const color = isColor(previous) ? previous : orange
    const colors = [color, color, color]
    const saved = record(JSON.parse(localStorage.getItem(storageKey) ?? 'null'))
    const gradient = restore(saved.gradient, { ...defaultGradient, startColor: color, endColor: color, pointerColor: color, colors }, gradientRanges, gradientPaletteLimit)
    const liquid = restore(saved.liquid, { ...defaultLiquid, colors }, liquidRanges, liquidPaletteLimit)
    gradient.blend = oneOf(record(saved.gradient).blend, gradientBlends, defaultGradient.blend)
    liquid.lightMode = oneOf(record(saved.liquid).lightMode, liquidLightModes, defaultLiquid.lightMode)
    return { gradient, liquid }
  } catch {
    return { gradient: defaultGradient, liquid: defaultLiquid }
  }
}

export function saveBackgroundSettings(settings: BackgroundSettings) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(settings))
  } catch {
    // The settings still apply for the current session.
  }
}
