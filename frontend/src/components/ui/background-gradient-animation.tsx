// Tác giả: Phạm Đức Khoa
// Id: 24149170
// Lần truy cập cuối: 17/12/2026
// Nội dung: Nền chuyển động cho ứng dụng đặt vé World Cup 2026

import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import type { BackgroundSettings } from '@/lib/background-settings'

const LiquidEther = lazy(() => import('./LiquidEther'))
const orbPositions = ['center', 'upper', 'lower', 'left', 'right']

export function BackgroundGradientAnimation({ settings, dark }: { settings: BackgroundSettings; dark: boolean }) {
  const { gradient, liquid } = settings
  const pointer = useRef<HTMLSpanElement>(null)
  const [motionAllowed, setMotionAllowed] = useState(false)
  const [liquidReady, setLiquidReady] = useState(false)
  const gradientCanFollow = gradient.enabled && gradient.interactive && !(liquid.enabled && liquidReady && liquid.mouseForce > 0)

  useEffect(() => {
    const preference = window.matchMedia('(prefers-reduced-motion: reduce)')
    const update = () => setMotionAllowed(!preference.matches)
    update()
    preference.addEventListener('change', update)
    return () => preference.removeEventListener('change', update)
  }, [])

  useEffect(() => {
    const glow = pointer.current
    if (!glow || !gradientCanFollow) return

    const canFollow = window.matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)')
    let frame = 0

    const hide = () => {
      cancelAnimationFrame(frame)
      glow.removeAttribute('data-active')
    }

    const follow = (event: PointerEvent) => {
      if (!canFollow.matches || event.pointerType !== 'mouse') return
      cancelAnimationFrame(frame)
      const { clientX, clientY } = event
      frame = requestAnimationFrame(() => {
        glow.style.transform = `translate3d(${clientX}px, ${clientY}px, 0) translate(-50%, -50%)`
        glow.setAttribute('data-active', '')
      })
    }

    window.addEventListener('pointermove', follow, { passive: true })
    window.addEventListener('blur', hide)
    document.documentElement.addEventListener('pointerleave', hide)
    canFollow.addEventListener('change', hide)
    return () => {
      hide()
      window.removeEventListener('pointermove', follow)
      window.removeEventListener('blur', hide)
      document.documentElement.removeEventListener('pointerleave', hide)
      canFollow.removeEventListener('change', hide)
    }
  }, [gradientCanFollow])

  return (
    <div className="app-backdrop" aria-hidden="true" style={{ '--liquid-opacity-scale': liquid.opacity / 100 } as CSSProperties}>
      {gradient.enabled && (
        <div className="ambient-gradient" data-animate={gradient.animate} style={{
          '--gradient-speed': gradient.speed, '--gradient-scale': gradient.size / 100,
          '--gradient-intensity': gradient.intensity, '--gradient-filter': gradient.blur ? `blur(${gradient.blur}px)` : 'none',
          '--gradient-blend': gradient.blend,
        } as CSSProperties}>
          {gradient.colors.map((color, index) => (
            <span key={index} className={`ambient-orb ambient-orb-${orbPositions[index]}`}
              style={{ '--orb-color': color } as CSSProperties} />
          ))}
          <span ref={pointer} className="ambient-pointer" style={{ '--orb-color': gradient.pointerColor } as CSSProperties} />
        </div>
      )}
      {motionAllowed && liquid.enabled && (
        <Suspense fallback={null}>
          <LiquidEther key={String(liquid.intro)} colors={liquid.colors}
            intensity={liquid.intensity} mouseForce={liquid.mouseForce} cursorSize={liquid.cursorSize}
            persistence={liquid.persistence} viscosity={liquid.viscosity} resolution={liquid.resolution}
            autoDemo={liquid.autoDemo} autoSpeed={liquid.autoSpeed} autoIntensity={liquid.autoIntensity}
            autoResumeDelay={liquid.autoResumeDelay} clickBurst={liquid.clickBurst} bounceEdges={liquid.bounceEdges}
            intro={liquid.intro} lightMode={liquid.lightMode === 'auto' ? !dark : liquid.lightMode === 'light'}
            maxDevicePixelRatio={1} onReadyChange={setLiquidReady} />
        </Suspense>
      )}
    </div>
  )
}
