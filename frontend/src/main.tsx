import { Activity, Bell, LayoutDashboard, BriefcaseBusiness, Building2, Calculator, Files, FolderCheck, Gavel, Pill, Search, TrendingUp } from 'lucide-react'
import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Button } from '@/components/ui/button'
import { DashboardShell } from './DashboardShell'
import { ProcurementCatalog } from './pages/co-hoi/ProcurementCatalog'
import { BidCase, BidQueue } from './BidWorkspace'
import { Capability } from './pages/ho-so-nang-luc/Capability'
import { BidPortfolio } from './BidPortfolio'
import { replaceLegacyRoute, routeParts } from './routes'
import { OverviewPage } from './pages/tong-quan/Overview'
import './styles.css'
import './dashboard.css'
import './pages/co-hoi/procurement.css'
import './bidWorkspace.css'
import './pages/shared/records.css'
import './pages/shared/page-density.css'
import './pages/tong-quan/overview.css'
import { Watch } from './pages/theo-doi/Watch'
import { RelatedRecords } from './pages/ho-so-lien-quan/RelatedRecords'
import { Organizations } from './pages/phan-tich-to-chuc/Organizations'
import { ReferencePrices } from './pages/gia-tham-chieu/ReferencePrices'
import { Market } from './pages/thi-truong-bao-cao/Market'
import { Auctions } from './pages/dau-gia/Auctions'
import { Medical } from './pages/y-te/Medical'
import { Tools } from './pages/cong-cu/Tools'
import '@fontsource/be-vietnam-pro/latin-400.css'
import '@fontsource/be-vietnam-pro/vietnamese-400.css'
import '@fontsource/be-vietnam-pro/latin-600.css'
import '@fontsource/be-vietnam-pro/vietnamese-600.css'

const extensionGroups = [
  { id: 'records', label: 'Hồ sơ và theo dõi', items: [
    { id: 'ho-so-lien-quan', label: 'Hồ sơ liên quan', icon: Files, page: RelatedRecords },
    { id: 'theo-doi', label: 'Theo dõi', icon: Bell, page: Watch },
  ] },
  { id: 'analysis', label: 'Phân tích', items: [
    { id: 'phan-tich/to-chuc', label: 'Tổ chức', icon: Building2, page: Organizations },
    { id: 'phan-tich/gia-tham-chieu', label: 'Giá tham chiếu', icon: TrendingUp, page: ReferencePrices },
    { id: 'phan-tich/thi-truong', label: 'Thị trường và báo cáo', icon: Activity, page: Market },
  ] },
  { id: 'specialized', label: 'Chuyên ngành và công cụ', items: [
    { id: 'y-te', label: 'Y tế', icon: Pill, page: Medical },
    { id: 'dau-gia', label: 'Đấu giá', icon: Gavel, page: Auctions },
    { id: 'cong-cu', label: 'Công cụ', icon: Calculator, page: Tools },
  ] },
] as const
const extensions = extensionGroups.flatMap(group => [...group.items])
const groups = [{ id: 'procurement', items: [
  { id: 'tong-quan', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'co-hoi', label: 'Cơ hội', icon: Search },
  { id: 'du-thau', label: 'Không gian dự thầu', icon: BriefcaseBusiness },
  { id: 'nang-luc', label: 'Hồ sơ năng lực', icon: FolderCheck },
] }, ...extensionGroups] as const

const root = document.getElementById('root')
if (!root) throw new Error('Không tìm thấy phần tử gốc.')
replaceLegacyRoute()

function App() {
  const [parts, setParts] = useState(routeParts)
  useEffect(() => {
    const refresh = () => setParts(routeParts())
    window.addEventListener('popstate', refresh)
    return () => window.removeEventListener('popstate', refresh)
  }, [])
  const [section = 'tong-quan', subpage, edition] = parts
  const extension = extensions.find(item => item.id === parts.join('/'))
  const active = extension?.id ?? (section === 'tong-quan' || section === 'du-thau' || section === 'nang-luc' ? section : 'co-hoi')
  const [code, version] = subpage?.split('~') ?? []
  let page = <section className="panel"><p>Không tìm thấy trang.</p><Button asChild variant="outline"><a href="/co-hoi">Về Cơ hội</a></Button></section>
  if (section === 'tong-quan' && !subpage) page = <OverviewPage />
  if (extension) page = <extension.page key={extension.id} />
  if (section === 'co-hoi' && (!subpage || edition) && parts.length <= 3) page = <ProcurementCatalog />
  if (section === 'nang-luc' && !subpage) page = <Capability />
  if (section === 'du-thau' && !edition) {
    if (!subpage) page = <BidQueue />
    else if (subpage === 'danh-muc') page = <BidPortfolio />
    else if (code && version) page = <BidCase key={subpage} code={code} version={version} />
  }
  return <DashboardShell brand="BidSphere" groups={groups} active={active} onNavigate={destination => {
    if (location.pathname !== '/' + destination) {
      history.pushState(null, '', '/' + destination)
      dispatchEvent(new PopStateEvent('popstate'))
    }
  }} themeStorageKey="bidsphere-theme">
    <div className="workspace procurement-workspace">{page}</div>
  </DashboardShell>
}
createRoot(root).render(<App />)
