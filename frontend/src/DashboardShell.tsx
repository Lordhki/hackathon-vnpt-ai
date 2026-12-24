import { ChevronLeft, Orbit, Menu, Moon, Sun } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { SidebarNavigation, useSidebarDock } from './SidebarNavigation'
import type { NavigationGroup } from './SidebarNavigation'

type Theme = 'light' | 'dark'

type DashboardShellProps<Page extends string> = {
  brand: string
  groups: readonly NavigationGroup<Page>[]
  active: Page
  onNavigate: (page: Page) => void
  themeStorageKey: string
  toolbar?: ReactNode
  children: ReactNode
}

export function DashboardShell<Page extends string>({
  brand, groups, active, onNavigate, themeStorageKey, toolbar, children,
}: DashboardShellProps<Page>) {
  const [collapsed, setCollapsed] = useState(() => window.innerWidth < 1280)
  const [menuOpen, setMenuOpen] = useState(false)
  const [theme, setTheme] = useState<Theme>(() => {
    try {
      return localStorage.getItem(themeStorageKey) === 'dark' ? 'dark' : 'light'
    } catch {
      return 'light'
    }
  })
  const sidebar = useRef<HTMLElement>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const focusHeading = useRef(false)
  const pageTitle = groups.flatMap(group => group.items).find(item => item.id === active)?.label ?? brand
  useSidebarDock(sidebar, collapsed)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem(themeStorageKey, theme) } catch { /* Apply for this session. */ }
  }, [theme, themeStorageKey])

  function navigate(page: Page) {
    focusHeading.current = menuOpen
    setMenuOpen(false)
    onNavigate(page)
    window.scrollTo(0, 0)
  }

  return (
    <div className={collapsed ? 'app sidebar-collapsed dashboard-shell' : 'app dashboard-shell'}>
      <aside ref={sidebar} className="desktop-nav">
        <div className="brand"><Orbit aria-hidden="true" /><span className="wordmark">{brand}</span></div>
        <SidebarNavigation groups={groups} active={active} collapsed={collapsed} onSelect={navigate} />
        <Button className="collapse-toggle" size="icon" variant="ghost" aria-expanded={!collapsed}
          aria-label={collapsed ? 'Mở rộng điều hướng' : 'Thu gọn điều hướng'}
          onClick={() => setCollapsed(value => !value)}>
          <ChevronLeft aria-hidden="true" />
        </Button>
      </aside>
      <main>
        <header className="toolbar">
          <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
            <SheetTrigger asChild>
              <Button className="mobile-menu" variant="ghost" size="icon" aria-label="Mở điều hướng"><Menu aria-hidden="true" /></Button>
            </SheetTrigger>
            <SheetContent side="left" className="mobile-sheet" onCloseAutoFocus={event => {
              if (focusHeading.current) {
                focusHeading.current = false
                event.preventDefault()
                heading.current?.focus({ preventScroll: true })
              }
            }}>
              <SheetTitle>{brand}</SheetTitle>
              <SidebarNavigation groups={groups} active={active} onSelect={navigate} />
            </SheetContent>
          </Sheet>
          <h1 ref={heading} className="toolbar-title" tabIndex={-1}>{pageTitle}</h1>
          {toolbar}
          <Button className="theme-toggle" variant="outline" size="icon"
            aria-label={theme === 'dark' ? 'Bật chế độ sáng' : 'Bật chế độ tối'}
            onClick={() => setTheme(current => current === 'dark' ? 'light' : 'dark')}>
            {theme === 'dark' ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
          </Button>
        </header>
        {children}
      </main>
    </div>
  )
}
