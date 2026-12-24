// Tác giả: Phạm Đức Khoa
// Id: 24149170
// Lần truy cập cuối: 17/12/2026
// Nội dung: Kiểu thuộc tính cho nền Liquid Ether

export default function LiquidEther(props: {
  colors?: string[]
  intensity?: number
  mouseForce?: number
  cursorSize?: number
  persistence?: number
  viscosity?: number
  resolution?: number
  clickBurst?: boolean
  bounceEdges?: boolean
  autoDemo?: boolean
  autoSpeed?: number
  autoIntensity?: number
  autoResumeDelay?: number
  intro?: boolean
  lightMode?: boolean
  backgroundColor?: string
  maxDevicePixelRatio?: number
  onReadyChange?: (ready: boolean) => void
}): import('react').ReactElement
