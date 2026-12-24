import { useEffect, useId, useLayoutEffect, useRef } from 'react'
import type { RefObject } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'

export type NavigationGroup<Page extends string> = {
  id: string
  label?: string
  items: readonly { id: Page; label: string; icon: LucideIcon }[]
}

type NavigationProps<Page extends string> = {
  groups: readonly NavigationGroup<Page>[]
  active: Page
  collapsed?: boolean
  onSelect: (page: Page) => void
}

export function SidebarNavigation<Page extends string>({ groups, active, collapsed = false, onSelect }: NavigationProps<Page>) {
  const sectionId = useId()
  const nav = useRef<HTMLElement>(null)
  const selection = useRef<HTMLSpanElement>(null)

  useLayoutEffect(() => {
    const root = nav.current
    const indicator = selection.current
    const selected = root?.querySelector<HTMLElement>('[aria-current="page"]')
    if (!root || !indicator || !selected) return

    const update = () => {
      indicator.style.transform = `translateY(${selected.offsetTop}px)`
      indicator.style.height = `${selected.offsetHeight}px`
    }
    update()
    const observer = new ResizeObserver(update)
    observer.observe(root)
    observer.observe(selected)
    root.querySelectorAll('.sidebar-group').forEach(group => observer.observe(group))
    return () => observer.disconnect()
  }, [active, collapsed, groups])

  return (
    <nav ref={nav} aria-label="Điều hướng chính" className="nav-links">
      <span ref={selection} className="sidebar-selection" aria-hidden="true" />
      {groups.map(group => (
        <div key={group.id} className="sidebar-group" data-group={group.id}
          role={group.label ? 'group' : undefined} aria-labelledby={group.label ? `${sectionId}-${group.id}` : undefined}>
          {group.label && <p className="sidebar-group-heading" id={`${sectionId}-${group.id}`}>{group.label}</p>}
          {group.items.map(({ id, label, icon: Icon }) => (
            <Button key={id} variant="ghost" className="sidebar-dock-item sidebar-nav-item"
              data-tooltip={collapsed ? label : undefined}
              aria-label={label} aria-current={active === id ? 'page' : undefined}
              onClick={() => onSelect(id)}>
              <span className="sidebar-icon"><Icon aria-hidden="true" /></span>
              <span className="sidebar-label" aria-hidden="true">{label}</span>
            </Button>
          ))}
        </div>
      ))}
    </nav>
  )
}

export function useSidebarDock(sidebar: RefObject<HTMLElement | null>, collapsed: boolean) {
  useEffect(() => {
    const root = sidebar.current
    if (!root || !collapsed) return
    const rail = root
    const motion = window.matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)')
    const items = Array.from(root.querySelectorAll<HTMLElement>('.sidebar-dock-item'))
    let frame = 0

    function reset() {
      cancelAnimationFrame(frame)
      frame = 0
      rail.classList.remove('dock-hovering')
      for (const item of items) {
        item.style.removeProperty('--dock-scale')
        item.style.removeProperty('--dock-shift')
      }
    }

    function move(event: PointerEvent) {
      if (!motion.matches || event.pointerType !== 'mouse') return
      if (!(event.target instanceof Element) || !event.target.closest('.sidebar-dock-item')) {
        reset()
        return
      }
      const pointer = event.clientY
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        rail.classList.add('dock-hovering')
        for (const item of items) {
          const bounds = item.getBoundingClientRect()
          const distance = Math.min(Math.abs(pointer - bounds.top - bounds.height / 2) / 90, 1)
          const influence = (1 + Math.cos(distance * Math.PI)) / 2
          item.style.setProperty('--dock-scale', String(1 + influence * .5))
          item.style.setProperty('--dock-shift', `${influence * 4}px`)
        }
      })
    }

    root.addEventListener('pointermove', move)
    root.addEventListener('pointerleave', reset)
    motion.addEventListener('change', reset)
    return () => {
      reset()
      root.removeEventListener('pointermove', move)
      root.removeEventListener('pointerleave', reset)
      motion.removeEventListener('change', reset)
    }
  }, [collapsed, sidebar])
}
