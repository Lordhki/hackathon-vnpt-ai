import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const notice = {
  code: 'DC2600238678', version: '00', name: 'Tư vấn giám sát thi công xây dựng',
  sector: 'Tư vấn', province: 'Tỉnh Sơn La', procuring_entity: 'Trường mầm non Vân Hồ',
  published_on: '2026-12-25', collected_at: '2026-12-24 17:28:17',
  closes_at: '2026-12-25 00:11:36.148', price: '4723000', price_unit: 'VND',
  is_online: 0, has_award: 1, files_saved: 1, sections_saved: 0,
}
const onlineNotice = {
  ...notice, code: 'IB2600644757', sector: 'Phi tư vấn', name: 'Vận chuyển sách năm 2027',
  is_online: 1, has_award: 0, files_saved: 0, sections_saved: 1,
}

async function fixtures(page: Page) {
  await page.route('**/api/procurement/notices?*', async route => {
    const params = new URL(route.request().url()).searchParams
    const scoped = [notice, onlineNotice].filter(item =>
      (!params.get('mode') || Number(params.get('mode') === 'online') === item.is_online) &&
      (!params.get('sector') || params.get('sector') === item.sector))
    const group = (item: typeof notice) => item.sections_saved > 0 ? 'text' : item.files_saved > 0 ? 'files' : 'missing'
    expect(params.get('saved_only')).toBe('true')
    const items = scoped.filter(item =>
      (!params.get('documents') || params.get('documents') === group(item)) &&
      (!params.get('q') || item.code.includes(params.get('q')!.toUpperCase())))
    await route.fulfill({ json: {
      items, total: items.length,
      document_facets: { text: scoped.filter(item => group(item) === 'text').length, files: scoped.filter(item => group(item) === 'files').length, missing: 0 },
      summary: {
        total: items.length,
        online: items.filter(item => item.is_online).length,
        with_text: items.filter(item => item.sections_saved).length,
        with_files: items.filter(item => item.files_saved).length,
        files_only: items.filter(item => item.files_saved && !item.sections_saved).length,
        first_date: '2026-12-25', last_date: '2026-12-25',
        by_sector: items.map(item => ({ sector: item.sector, count: 1 })),
      },
    } })
  })
  await page.route('**/api/procurement/notices/*/00?saved_only=true', async route => {
    const isOnline = route.request().url().includes(onlineNotice.code)
    await route.fulfill({ json: {
      ...(isOnline ? onlineNotice : notice),
      saved_versions: [{ version: '00', collected_at: notice.collected_at }],
      official_url: 'https://muasamcong.mof.gov.vn/web/guest/contractor-selection',
      bid_form: isOnline ? 'Đấu thầu rộng rãi' : 'Chỉ định thầu rút gọn',
      award_published_at: isOnline ? null : '2026-12-25 00:11:33',
      award_decided_on: isOnline ? null : '2026-12-21',
      plan_no: 'PL2600481505',
      is_multi_lot: isOnline ? 0 : null,
      award_price: isOnline ? 4000000 : null,
      award_price_unit: isOnline ? 'VND' : null,
      decision_excerpt: isOnline ? null : { item_key: 'attachment:award', fields: [
        { key: 'winner', value: 'Nhà thầu minh họa', page: 2 },
        { key: 'price', value: 4500000, page: 2 },
      ] },
      materials: isOnline
        ? [{ item_key: 'section:technical:1', label: 'Yêu cầu kỹ thuật', text_saved: 1, downloaded: 0 }]
        : [{ item_key: 'attachment:award', label: 'Quyết định kết quả.pdf', text_saved: 0, downloaded: 1, is_award_decision: true }],
    } })
  })
  await page.route('**/materials/section%3Atechnical%3A1/content?saved_only=true', route => route.fulfill({
    json: { text: 'Văn bản yêu cầu kỹ thuật đã lưu.', page: 1 },
  }))
}

test('Dashboard chỉ hiển thị dữ liệu thu thập và giữ bộ lọc khi quay lại', async ({ page }) => {
  await fixtures(page)
  await page.goto('/co-hoi')
  await expect(page.getByRole('heading', { name: 'Cơ hội', exact: true })).toBeVisible()
  await expect(page.getByRole('status')).toContainText('2 mã thông báo có bản lưu')
  const documents = page.getByRole('combobox', { name: 'Tài liệu', exact: true })
  const charts = page.getByRole('region', { name: 'Tổng quan theo bộ lọc' })
  const list = page.getByRole('region', { name: 'Danh sách thông báo' })
  await expect(charts).toBeHidden()
  await page.locator('details.catalog-overview > summary').click()
  await expect(charts).toBeVisible()
  const aboveList = await charts.evaluate((element, id) =>
    Boolean(element.compareDocumentPosition(document.getElementById(id)!) & Node.DOCUMENT_POSITION_FOLLOWING), 'danh-sach')
  expect(aboveList).toBe(true)
  const coverage = charts.getByRole('figure', { name: /Tài liệu đã lưu/ })
  await expect(coverage).toContainText('2 mã trước khi lọc tài liệu')
  await coverage.getByRole('button', { name: /Chỉ có tệp lưu/ }).click()
  await expect(documents).toHaveValue('files')
  await expect(coverage.getByRole('button', { name: /Chỉ có tệp lưu/ })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('status')).toContainText('1 mã thông báo')
  await documents.selectOption('')
  const sectorChart = page.getByRole('button', { name: 'Tư vấn, 1 thông báo', exact: true })
  await sectorChart.press('Enter')
  await expect(page.getByRole('combobox', { name: 'Lĩnh vực' })).toBeFocused()
  await expect(page.getByRole('status')).toContainText('1 mã thông báo')
  const detailLink = page.getByRole('link', { name: notice.name })
  await detailLink.click()
  await expect(page.getByRole('heading', { name: notice.name })).toBeFocused()
  await expect(page.getByText('4.723.000 ₫')).toBeVisible()
  await expect(page.getByRole('region', { name: 'Các mốc của gói thầu' }).getByRole('listitem').first()).toContainText('Phê duyệt kết quả')
  await expect(page.getByText('PL2600481505', { exact: true })).toBeVisible()
  const columns = page.locator('.notice-dashboard > .notice-column')
  await expect(columns).toHaveCount(2)
  await expect(columns.first().locator('section')).toHaveCount(2)
  await expect(list).toHaveCount(0)
  const [facts, timeline, files, awardBounds] = await columns.locator(':scope > section').evaluateAll(elements =>
    elements.map(element => {
      const { x, y, width, bottom } = element.getBoundingClientRect()
      return { x, y, width, bottom }
    }))
  expect(facts.width).toBeCloseTo(files.width)
  expect(facts.y).toBeCloseTo(files.y)
  expect(timeline.y).toBeCloseTo(facts.bottom + 16)
  expect(awardBounds.y).toBeCloseTo(files.bottom + 16)
  const award = page.getByRole('region', { name: 'Kết quả lựa chọn nhà thầu' })
  await expect(award.getByText('Nhà thầu minh họa')).toBeVisible()
  await expect(award.getByText('4.500.000 ₫')).toBeVisible()
  await expect(award.getByRole('link', { name: 'Mở trang 2 của quyết định, mục Nhà thầu trúng' })).toHaveAttribute('href', /file\?saved_only=true#page=2$/)
  await page.getByRole('button', { name: 'Xem tài liệu' }).click()
  await expect(page.getByRole('region', { name: 'Hồ sơ và tài liệu' })).toBeFocused()
  await expect(page.getByText('Quyết định phê duyệt kết quả lựa chọn nhà thầu')).toBeVisible()
  await expect(page.getByRole('link', { name: /Mở bản lưu/ })).toHaveAttribute('href', /materials\/attachment%3Aaward\/file\?saved_only=true$/)
  await page.getByRole('button', { name: 'Về danh sách' }).click()
  await expect(detailLink).toBeFocused()
  await expect(page.locator('.procurement-advanced > summary')).toContainText('Tư vấn')
  await page.locator('.procurement-advanced > summary').click()
  await expect(page.getByRole('combobox', { name: 'Lĩnh vực' })).toHaveValue('Tư vấn')
})

test('Đọc trích đoạn E-HSMT trên điện thoại với chế độ tối', async ({ page }) => {
  await fixtures(page)
  await page.setViewportSize({ width: 390, height: 850 })
  await page.goto('/co-hoi')
  await page.getByRole('button', { name: 'Bật chế độ tối' }).click()
  await expect(page.locator('.procurement-table tbody a').first()).toBeInViewport()
  await page.getByText('Lọc thêm', { exact: true }).click()
  await page.getByRole('combobox', { name: 'Tham dự' }).selectOption('online')
  await expect(page.getByRole('status')).toContainText('1 mã thông báo')
  await page.getByRole('link', { name: onlineNotice.name }).click()
  const order = await page.locator('.notice-column > section').evaluateAll(elements =>
    elements.map(element => Math.round(element.getBoundingClientRect().y)))
  expect(order).toEqual([...new Set(order)].sort((a, b) => a - b))
  const comparison = page.getByRole('figure', { name: /So sánh giá gói và giá trúng thầu/ })
  await expect(comparison).toContainText('4.000.000 ₫')
  await comparison.getByRole('button', { name: '% giá gói' }).click()
  await expect(comparison.getByRole('button', { name: '% giá gói' })).toHaveAttribute('aria-pressed', 'true')
  await expect(comparison.getByRole('list')).toContainText('84,7%')
  const section = page.getByRole('button', { name: 'Yêu cầu kỹ thuật' })
  await section.click()
  await expect(section).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByText('Văn bản yêu cầu kỹ thuật đã lưu.')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})

test('Thử lại sau lỗi tải dữ liệu và hiển thị danh mục trống', async ({ page }) => {
  await page.route('**/api/procurement/notices?*', route => route.fulfill({ json: {
    items: [], total: 0, summary: { total: 0, online: 0, with_text: 0, with_files: 0, files_only: 0, first_date: null, last_date: null, by_sector: [] },
  } }))
  await page.route('**/api/procurement/notices?*', route => route.fulfill({
    status: 503, json: { detail: 'Máy chủ tạm gián đoạn.' },
  }), { times: 1 })
  await page.goto('/co-hoi')
  await expect(page.getByRole('alert')).toContainText('Máy chủ tạm gián đoạn.')
  await page.getByRole('button', { name: 'Thử lại' }).click()
  await expect(page.getByRole('status')).toHaveText('0 mã thông báo có bản lưu')
  await expect(page.getByText('Danh mục chưa có thông báo kèm trích đoạn hoặc tệp lưu.')).toBeVisible()
})

test('Biểu đồ lĩnh vực phân trang và tìm được nhóm ở trang sau', async ({ page }) => {
  const sectorFacets = ['Xây lắp', 'Tư vấn', 'Phi tư vấn', 'Hàng hóa', 'Y tế', 'Viễn thông', 'Năng lượng', 'Giáo dục']
    .map((sector, index) => ({ sector, count: 10 - index }))
  await page.route('**/api/procurement/notices?*', route => {
    const selected = new URL(route.request().url()).searchParams.get('sector')
    const current = selected ? sectorFacets.filter(item => item.sector === selected) : sectorFacets
    const total = current.reduce((sum, item) => sum + item.count, 0)
    return route.fulfill({ json: {
      items: [], total, sector_facets: sectorFacets,
      summary: { total, online: 0, with_text: 0, with_files: 0, files_only: 0, first_date: null, last_date: null, by_sector: current },
    } })
  })
  await page.setViewportSize({ width: 390, height: 850 })
  await page.goto('/co-hoi')
  await page.locator('details.catalog-overview > summary').click()
  const chart = page.getByRole('figure', { name: /Thông báo theo lĩnh vực/ })
  await expect(chart.locator('.sector-rank-row')).toHaveCount(5)
  await expect(chart).toContainText('52 mã trước khi lọc lĩnh vực')
  await chart.getByRole('button', { name: 'Nhóm lĩnh vực sau' }).press('Enter')
  await expect(chart.locator('.sector-rank-row')).toHaveCount(3)
  await expect(chart.getByRole('button', { name: 'Viễn thông, 5 thông báo' })).toBeVisible()
  const search = chart.getByRole('searchbox', { name: 'Tìm lĩnh vực' })
  await search.fill('vien thong')
  const sector = chart.getByRole('button', { name: 'Viễn thông, 5 thông báo' })
  await sector.click()
  await expect(page.getByRole('combobox', { name: 'Lĩnh vực' })).toHaveValue('Viễn thông')
  await expect(page.getByRole('status')).toContainText('5 mã thông báo')
  await expect(chart.locator('.sector-rank-row')).toHaveCount(5)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})

test('Không gian dự thầu giữ bộ lọc và sàng lọc độc lập với hàng đợi', async ({ page }) => {
  let profileFails = true
  await page.route('**/api/bid-workspace/profile', route => profileFails
    ? route.fulfill({ status: 503, json: { detail: 'Fixture: hồ sơ tạm thời lỗi' } })
    : route.fulfill({ json: { focus: 'Hạ tầng máy chủ và thiết bị mạng cho trung tâm dữ liệu' } }))
  await page.route('**/api/procurement/notices?*', route => route.fulfill({ json: { items: [
    { ...onlineNotice, fit_reasons: ['Khớp thiết bị'] },
    { ...onlineNotice, code: 'IB2600644700', name: 'Thiết bị mạng', fit_reasons: ['Khớp mạng'] },
    { ...onlineNotice, code: 'IB2600644701', name: 'Khảo sát công trình' },
  ] } }))
  await page.route('**/api/bid-workspace/cases', route => route.fulfill({ json: {
    today: '2026-12-25',
    items: [{ ...onlineNotice, decision: null, newer_saved: false, profile_changed: false,
      tasks: [{ requirement: 'revenue', owner: 'Chuyên viên A', due_on: '2026-12-24', done: 0 }] }],
  } }))
  await page.route('**/api/bid-workspace/*/*/analysis?*', route => route.fulfill({ json: {
    name: onlineNotice.name, closes_at: null, requirements: [{
      key: 'revenue', label: 'Doanh thu bình quân', state: 'missing_source', minimum: null,
      provided: null, sources: [], proofs: [], gap: '', confirmation: '',
    }], suggestion: 'review', eligibility: 'open', notes: [], tasks: [],
    read_blocks: 0, go_available: false,
  } }))
  await page.goto('/du-thau')
  const queue = page.getByRole('region', { name: 'Hàng đợi của đội' })
  const screening = page.getByRole('region', { name: 'Sàng lọc cơ hội' })
  await expect(screening.getByRole('alert')).toContainText('Chưa tải được hồ sơ năng lực')
  await queue.getByRole('button', { name: /Việc quá hạn/ }).click()
  await queue.getByRole('link', { name: 'Doanh thu bình quân' }).click()
  await expect(page.getByRole('button', { name: /Doanh thu bình quân/ })).toBeFocused()
  await page.getByRole('link', { name: 'Về hàng đợi' }).click()
  await expect(queue.getByRole('button', { name: /Việc quá hạn/ })).toHaveAttribute('aria-pressed', 'true')
  await queue.getByRole('button', { name: /Gói cần rà hoặc duyệt/ }).click()
  await queue.getByRole('link', { name: onlineNotice.name }).click()
  await page.getByRole('link', { name: 'Về hàng đợi' }).click()
  await expect(queue.getByRole('button', { name: /Gói cần rà hoặc duyệt/ })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('link', { name: onlineNotice.name })).toHaveCount(1)

  profileFails = false
  await screening.getByRole('button', { name: 'Thử lại' }).click()
  await expect(screening.getByRole('link', { name: 'Xem gói theo mức khớp' }))
    .toHaveAttribute('href', '/co-hoi?open=true&documents=text&sort=fit')
  await expect(screening.getByRole('link', { name: 'Thiết bị mạng' })).toHaveAttribute(
    'href', '/co-hoi/IB2600644700/00?open=true&documents=text&sort=fit#tai-lieu')
  await expect(screening.getByRole('link', { name: onlineNotice.name })).toHaveCount(0)
  await expect(screening.getByText('Khảo sát công trình')).toHaveCount(0)

  for (const width of [1440, 768, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const theme of ['light', 'dark']) {
      const toggle = page.getByRole('button', { name: theme === 'dark' ? 'Bật chế độ tối' : 'Bật chế độ sáng' })
      if (await toggle.count()) await toggle.click()
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
      const left = (await queue.boundingBox())!
      const right = (await screening.boundingBox())!
      if (width === 1440) {
        expect(right.x).toBeGreaterThan(left.x + left.width)
        expect(left.width / right.width).toBeCloseTo(1.5, 1)
      } else {
        expect(right.y).toBeGreaterThan(left.y + left.height)
        expect(right.x).toBeCloseTo(left.x, 0)
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
      const output = process.env.BIDSPHERE_SCREENSHOT_DIR
      if (output) await page.screenshot({ path: output + '/du-thau-' + width + '-' + theme + '.png', fullPage: true })
    }
  }
})

test('Hồ sơ năng lực giữ bản sửa khi lưu lỗi và gửi đúng revision', async ({ page }) => {
  let profile = {
    name: 'Đội thử nghiệm', focus: 'Thiết bị', revenue_vnd: 0, similar_vnd: null,
    personnel: '', documents: '', revision: 'ban-1',
  }
  let reject = true
  await page.route('**/api/bid-workspace/profile', async route => {
    if (route.request().method() === 'PUT') {
      const body = route.request().postDataJSON()
      expect(body.revision).toBe(profile.revision)
      if (reject) return route.fulfill({ status: 409, json: { detail: 'Hồ sơ vừa được cập nhật' } })
      profile = { ...body, revision: 'ban-2' }
    }
    await route.fulfill({ json: profile })
  })
  await page.goto('/nang-luc')
  const documentNotes = page.getByRole('textbox', { name: 'Minh chứng, kỳ và hiệu lực' })
  await expect(page.getByRole('spinbutton', { name: 'Doanh thu bình quân (VND)' })).toHaveValue('0')
  await expect(page.getByRole('spinbutton', { name: 'Giá trị hợp đồng tương tự (VND)' })).toHaveValue('')
  await documentNotes.fill('Hợp đồng A, thiếu ngày nghiệm thu.')
  const save = page.getByRole('button', { name: 'Lưu cập nhật' })
  await save.click()
  await expect(page.getByRole('alert')).toContainText('Hồ sơ vừa được cập nhật')
  await expect(documentNotes).toHaveValue('Hợp đồng A, thiếu ngày nghiệm thu.')
  await page.getByRole('button', { name: 'Tải lại hồ sơ' }).click()
  await page.getByRole('button', { name: 'Tiếp tục sửa' }).click()
  await expect(documentNotes).toHaveValue('Hợp đồng A, thiếu ngày nghiệm thu.')
  reject = false
  await save.click()
  await expect(page.getByRole('status')).toContainText('Đã lưu hồ sơ năng lực')
  await page.reload()
  await expect(documentNotes).toHaveValue('Hợp đồng A, thiếu ngày nghiệm thu.')
  for (const width of [1440, 768, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const theme of ['light', 'dark']) {
      const toggle = page.getByRole('button', { name: theme === 'dark' ? 'Bật chế độ tối' : 'Bật chế độ sáng' })
      if (await toggle.count()) await toggle.click()
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
      const form = (await page.getByRole('heading', { name: 'Thông tin và giá trị khai báo' }).boundingBox())!
      const notes = (await page.getByRole('heading', { name: 'Ghi chú minh chứng' }).boundingBox())!
      if (width === 1440) expect(notes.x).toBeGreaterThan(form.x)
      else expect(notes.y).toBeGreaterThan(form.y)
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
      const output = process.env.BIDSPHERE_SCREENSHOT_DIR
      if (output) await page.screenshot({ path: output + '/nang-luc-' + width + '-' + theme + '.png', fullPage: true })
    }
  }
})

test('BidTwin so phương án theo cùng tiêu chí và tính lại khi đổi minh chứng', async ({ page }) => {
  await page.goto('/du-thau/danh-muc')
  const comparison = page.getByRole('table', { name: 'So phương án với cùng giới hạn giờ và vốn' })
  await expect(comparison.getByRole('row', { name: /Gói được chọn/ })).toContainText('A + B')
  await expect(page.getByText('Còn 0 giờ', { exact: true })).toBeVisible()
  await expect(page.getByText('Còn 100 triệu đồng', { exact: true })).toBeVisible()
  await page.locator('#evidence-HD-02 select').selectOption('pending')
  await expect(comparison.getByRole('row', { name: /Gói được chọn/ })).toContainText('A + D')
  await page.locator('#evidence-HD-02 select').selectOption('verified')
  await expect(comparison.getByRole('row', { name: /Gói được chọn/ })).toContainText('A + B')
})

test('Chi tiết liên kết thông báo cùng kế hoạch theo đúng mã và bản', async ({ page }) => {
  await fixtures(page)
  await page.goto('/co-hoi/' + notice.code + '/00')
  const related = page.locator('.related-plan')
  await related.getByText('Thông báo cùng kế hoạch PL2600481505').click()
  await expect(related.getByText(/Đang xem/)).toContainText(notice.code)
  await expect(related.getByRole('link', { name: new RegExp(onlineNotice.code) })).toHaveAttribute(
    'href', '/co-hoi/' + onlineNotice.code + '/00?plan=PL2600481505')
  await expect(related.getByRole('link', { name: 'Xem toàn bộ thông báo cùng kế hoạch' })).toHaveAttribute(
    'href', '/co-hoi?plan=PL2600481505')
})

test('shows which team proof counts for a tender and why the others do not', async ({ page }) => {
  const source = { label: 'Mục 2.1', location: 'Webform', page: null, quote: 'averageRevenue.totalRevenueMin: 4348000000', link: '#', item_key: 'a' }
  const requirement = { key: 'revenue', label: 'Doanh thu bình quân', state: 'declared', minimum: 4348000000, provided: 5000000000,
    provided_by: 'profile', sources: [source], gap: 'Thiếu báo cáo tài chính năm 2025.', confirmation: '', proofs: [
      { id: 1, title: 'Báo cáo tài chính 2024', holder: '', value_vnd: 4400000000, usable: true, reason: 'Đúng năm gói yêu cầu.', link: '/api/bid-workspace/proofs/1/file' },
      { id: 2, title: 'Báo cáo tài chính 2022', holder: '', value_vnd: 4000000000, usable: false, reason: 'Gói này tính các năm 2023, 2024, 2025.', link: null }] }
  const analysis = { name: 'Gói thử', closes_at: null, suggestion: 'review', eligibility: 'open', notes: [], tasks: [], read_blocks: 1, go_available: false }
  let current: object = requirement
  await page.route('**/api/bid-workspace/*/*/analysis?*', route => route.fulfill({ json: { ...analysis, requirements: [current] } }))
  await page.goto('/du-thau/IB2600000001~00')
  const evidence = page.getByRole('region', { name: 'Căn cứ của điều kiện' })
  await expect(page.getByRole('button', { name: /Doanh thu bình quân/ })).toContainText('Đạt theo số tự khai · thiếu minh chứng')
  await expect(evidence).toContainText('Đã khai 5.000.000.000')
  await expect(evidence).toContainText('Thiếu báo cáo tài chính năm 2025.')
  await expect(evidence.getByRole('listitem').filter({ hasText: 'Báo cáo tài chính 2024' })).toContainText('Đúng năm gói yêu cầu.')
  await expect(evidence.getByRole('link', { name: 'Báo cáo tài chính 2024' })).toHaveAttribute('href', '/api/bid-workspace/proofs/1/file')
  await expect(evidence.getByRole('listitem').filter({ hasText: 'Báo cáo tài chính 2022' })).toContainText('Không tính: Gói này tính các năm 2023, 2024, 2025.')
  await expect(evidence.getByRole('link', { name: 'Bổ sung trong Hồ sơ năng lực' })).toBeVisible()
  await expect(evidence.getByLabel('Minh chứng đã đối chiếu')).toHaveCount(0)

  current = { ...requirement, state: 'value_met', provided: 4400000000, provided_by: 'proof', gap: '' }
  await page.reload()
  await expect(evidence).toContainText('Theo minh chứng 4.400.000.000')
  await expect(evidence.getByLabel('Minh chứng đã đối chiếu')).toBeVisible()
})
