import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const first = {
  code: 'IB2600000001', version: '01', name: 'Thiết bị mạng mẫu', sector: 'Hàng hóa',
  province: 'Hà Nội', published_on: '2026-11-01', collected_at: '2026-12-25 02:10:00',
  closes_at: '2026-12-28 09:00:00', has_award: 1, documents: 'text', price: 100000000, price_unit: 'VND',
  plan_no: 'PL2600000001', investor_code: 'ORG0001', investor_name: 'Đơn vị mẫu',
  procuring_entity_code: 'ORG0003', procuring_entity: 'Bên mời mẫu', award_winner_codes: ['ORG0002'],
  award_winners: ['Nhà thầu mẫu'], award_price: 90000000, award_price_unit: 'VND',
  award_decided_on: '2026-12-20', is_multi_lot: 0, opened_at: '2026-12-01',
}
const second = { ...first, code: 'IB2600000002', version: '02', name: 'Hạ tầng mẫu',
  published_on: '2026-12-01', investor_code: 'ORG0004', has_award: 0, award_price: null, award_decided_on: null }
async function saved(page: Page, current = () => first) {
  await page.route('**/api/procurement/notices?*', route => route.fulfill({
    json: { items: [current(), second], total: 2, as_of: first.collected_at },
  }))
  await page.route('**/api/procurement/notices/*/*?*', route => route.fulfill({
    json: route.request().url().includes(second.code) ? second : current(),
  }))
}

test('Mở đủ tám tuyến và kiểm bố cục tại ba kích thước, hai theme', async ({ page }) => {
  await saved(page)
  const pages = [
    ['/ho-so-lien-quan','Hồ sơ liên quan','Tra cứu hồ sơ và kết quả'],
    ['/theo-doi','Theo dõi','Theo dõi bản lưu'],
    ['/phan-tich/to-chuc','Tổ chức','Tra cứu theo vai trò'],
    ['/phan-tich/gia-tham-chieu','Giá tham chiếu','Tập mẫu giá'],
    ['/phan-tich/thi-truong','Thị trường và báo cáo','Phạm vi thị trường'],
    ['/y-te','Y tế','Tra cứu hoạt chất và quy cách'],
    ['/dau-gia','Đấu giá','Tra cứu tài sản và kết quả'],
    ['/cong-cu','Công cụ','Lập dự toán'],
  ]
  for (const [path, name, heading] of pages) {
    await page.goto(path)
    await expect(page.getByRole('heading', { name, exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { name: heading })).toBeVisible()
    const loading = page.getByText('Đang tải dữ liệu…', { exact: true })
    await expect(loading).toHaveCount(0)
    await expect(page.getByRole('alert')).toHaveCount(0)
    if (!path.startsWith('/phan-tich/thi-truong')) {
      await page.setViewportSize({ width: 1850, height: 960 })
      const content = page.locator('.page-density')
      await expect(content).toHaveCSS('font-size', '16px')
      expect((await content.boundingBox())!.width).toBeGreaterThan(1450)
    }
    for (const width of [1440, 768, 390]) {
      await page.setViewportSize({ width, height: 900 })
      for (const theme of ['light', 'dark']) {
        const toggle = page.getByRole('button', { name: theme === 'light' ? 'Bật chế độ sáng' : 'Bật chế độ tối' })
        if (await toggle.count()) await toggle.click()
        await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
        const output = process.env.BIDSPHERE_SCREENSHOT_DIR
        if (output && (width === 1440 && theme === 'light' || width === 390 && theme === 'dark'))
          await page.screenshot({ path: output + '/' + path.slice(1).replaceAll('/', '-') + '-' + width + '-' + theme + '.png', fullPage: true })
      }
    }
  }
  await page.getByRole('button', { name: 'Mở điều hướng' }).click()
  await page.getByRole('button', { name: 'Theo dõi', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Theo dõi', exact: true })).toBeFocused()
})

test('Theo dõi khử trùng sự kiện giữa hai bộ lọc và mở đúng bản', async ({ page }) => {
  let current = first
  await saved(page, () => current)
  await page.goto('/theo-doi')
  for (const name of ['Thiết bị A', 'Thiết bị B']) {
    await page.getByRole('textbox', { name: 'Tên bộ lọc' }).fill(name)
    await page.getByRole('button', { name: 'Tạo bộ lọc' }).click()
  }
  await page.getByRole('button', { name: 'Kiểm tra thay đổi' }).click()
  await expect(page.getByText(/2 mã ở lần kiểm gần nhất/)).toHaveCount(2)
  current = { ...first, version: '02', closes_at: '2026-12-29 09:00:00' }
  await page.getByRole('button', { name: 'Kiểm tra thay đổi' }).click()
  await page.getByRole('combobox', { name: 'Loại thay đổi' }).selectOption('Đổi hạn')
  await expect(page.getByText('Thiết bị A, Thiết bị B', { exact: false })).toHaveCount(1)
  await expect(page.getByRole('link', { name: 'Mở bản 02' })).toHaveAttribute('href', '/co-hoi/IB2600000001/02')
  await page.getByRole('button', { name: 'Đánh dấu đã đọc' }).click()
  await expect(page.getByText('Chưa có sự kiện trong phạm vi đang xem.')).toBeVisible()
})

test('Thị trường lọc đúng kỳ, mở bản nguồn và xuất CSV', async ({ page }) => {
  await saved(page)
  await page.goto('/phan-tich/thi-truong')
  await page.getByRole('group', { name: 'Lọc bảng theo kỳ đăng' }).getByRole('button', { name: /2026-11/ }).click()
  const table = page.getByRole('table', { name: 'Thông báo trong kỳ' })
  await expect(table.getByRole('link', { name: first.name })).toHaveAttribute('href', '/co-hoi/' + first.code + '/01')
  await expect(table.getByText(second.name)).toHaveCount(0)
  await page.getByRole('button', { name: 'Xem trước báo cáo' }).click()
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Xuất CSV' }).click()])
  expect(download.suggestedFilename()).toBe('bidsphere-bao-cao.csv')
})

test('Phân biệt hai tổ chức trùng tên và mở giá của cùng tập bản lưu', async ({ page }) => {
  await saved(page)
  await page.goto('/phan-tich/to-chuc?role=investor&code=ORG0001')
  await expect(page.getByRole('heading', { name: 'Đơn vị mẫu', exact: true })).toBeVisible()
  await page.getByRole('combobox', { name: 'So cùng vai trò và phạm vi' }).selectOption('ORG0004')
  await expect(page.getByRole('table', { name: 'So sánh tổ chức' }).getByRole('columnheader', { name: 'ORG0004' })).toBeVisible()
  await page.goto('/phan-tich/gia-tham-chieu?code=' + first.code)
  await expect(page.getByRole('cell', { name: 'Gói đang đối chiếu', exact: true })).not.toBeVisible()
  await page.getByText('Mẫu bị loại', { exact: false }).click()
  await expect(page.getByRole('cell', { name: 'Gói đang đối chiếu', exact: true })).toBeVisible()
  await page.goto('/ho-so-lien-quan?mode=opening')
  await expect(page.getByRole('table', { name: 'Hồ sơ khớp bộ lọc' }).getByRole('link', { name: first.name })).toBeVisible()
})

test('Xem thử chuyên ngành tách đúng quy cách và dự toán kiểm đơn vị', async ({ page }) => {
  await page.goto('/dau-gia')
  await expect(page.getByText('Chưa có tập dữ liệu đã kết nối.')).toBeVisible()
  await page.getByRole('button', { name: 'Xem thử với dữ liệu mô phỏng' }).click()
  await page.getByRole('combobox', { name: 'Nguồn', exact: true }).selectOption('Thi hành án')
  await page.getByRole('button', { name: 'Lô ô tô bàn giao thi hành án' }).click()
  await page.getByText('Lịch sử đổi lịch', {exact: true}).click()
  await expect(page.getByText('Hạn cũ 10/01/2027.', { exact: false })).toBeVisible()
  await page.goto('/y-te')
  await page.getByRole('button', { name: 'Xem thử với dữ liệu mô phỏng' }).click()
  await page.getByRole('button', { name: /500 mg/ }).click()
  await page.getByRole('button', { name: /Mở dòng mô phỏng YT-01/ }).click()
  await page.getByRole('link', { name: 'Mở quy cách trong Dự toán' }).click()
  await expect(page.getByRole('textbox', { name: 'Đơn vị tính' })).toHaveValue('Viên')
  await page.getByRole('spinbutton', { name: 'Số lượng' }).fill('20')
  await page.getByRole('button', { name: 'Thêm dòng' }).click()
  await page.getByRole('textbox', { name: 'Đơn vị của mẫu' }).fill('Gói')
  await page.getByRole('spinbutton', { name: 'Đơn giá (VND)' }).fill('700')
  await page.getByLabel('Kỳ giá').fill('2026-12')
  await page.getByRole('textbox', { name: 'Căn cứ và giả định thuế' }).fill('Căn cứ kiểm thử')
  await page.getByRole('button', { name: 'Duyệt giá' }).click()
  await expect(page.getByRole('alert')).toContainText('Đơn vị mẫu phải trùng')
  await page.getByRole('textbox', { name: 'Đơn vị của mẫu' }).fill('Viên')
  await page.getByRole('button', { name: 'Duyệt giá' }).click()
  await expect(page.getByRole('status')).toContainText('14.000')
})

test('Thị trường một kỳ dùng cơ cấu và lọc đúng bảng', async ({ page }) => {
  const items = [first, { ...second, published_on: '2026-11-15', sector: 'Xây lắp' }]
  await page.route('**/api/procurement/notices?*', route => route.fulfill({
    json: { items, total: 2, as_of: first.collected_at },
  }))
  await page.goto('/phan-tich/thi-truong')
  await expect(page.getByRole('group', { name: 'Lọc bảng theo kỳ đăng' })).toHaveCount(0)
  await page.getByRole('group', { name: 'Lọc bảng theo lĩnh vực' }).getByRole('button', { name: /Xây lắp/ }).click()
  const table = page.getByRole('table', { name: 'Thông báo trong kỳ' })
  await expect(table.getByRole('link', { name: second.name })).toBeVisible()
  await expect(table.getByRole('link', { name: first.name })).toHaveCount(0)
  await expect(table.locator('tbody td').first()).toHaveCSS('font-size', '15px')
  const chart = page.locator('.market-breakdown')
  const results = page.locator('.market-list')
  const desktopChart = (await chart.boundingBox())!
  const desktopResults = (await results.boundingBox())!
  expect(desktopResults.x).toBeGreaterThan(desktopChart.x + desktopChart.width)
  expect(desktopResults.y).toBeCloseTo(desktopChart.y, 0)
  await page.setViewportSize({ width: 390, height: 850 })
  const mobileChart = (await chart.boundingBox())!
  const mobileResults = (await results.boundingBox())!
  expect(mobileResults.y).toBeGreaterThan(mobileChart.y + mobileChart.height)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})

test('Giá tham chiếu chỉ mở dải P10–P90 khi chọn đủ 5 dòng', async ({ page }) => {
  const items = Array.from({ length: 6 }, (_, index) => ({
    ...first, code: 'IB260000000' + (index + 1), award_price: (index + 1) * 1000000,
  }))
  await page.route('**/api/procurement/notices?*', route => route.fulfill({ json: { items, total: items.length, as_of: first.collected_at } }))
  await page.route('**/api/procurement/notices/*/*?*', route => {
    const code = new URL(route.request().url()).pathname.split('/')[4]
    return route.fulfill({ json: items.find(item => item.code === code)! })
  })
  await page.goto('/phan-tich/gia-tham-chieu?code=' + items[5].code)
  const table = page.getByRole('table', { name: 'Giá trúng theo bản lưu' })
  const plot = page.locator('.price-distribution')
  await expect(table.getByRole('checkbox')).toHaveCount(5)
  await expect(plot).toHaveCount(0)
  for (let i = 0; i < 4; i++) await table.getByRole('checkbox').nth(i).check()
  await expect(plot).toHaveCount(0)
  await table.getByRole('checkbox').nth(4).check()
  await expect(plot).toContainText('1.400.000 ₫')
  await expect(plot).toContainText('3.000.000 ₫')
  await expect(plot).toContainText('4.600.000 ₫')
  await expect(plot.getByRole('link').first()).toHaveAttribute('href', '/co-hoi/' + items[0].code + '/01#tai-lieu')
})

test('Sidebar chuyên ngành giữ nhóm tĩnh và chọn đúng tuyến', async ({ page }) => {
  await saved(page)
  await page.goto('/co-hoi')
  const group = page.getByRole('group', { name: 'Chuyên ngành và công cụ' })
  await expect(group.getByRole('button', { name: 'Y tế', exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Chuyên ngành và công cụ', exact: true })).toHaveCount(0)
  await group.getByRole('button', { name: 'Đấu giá', exact: true }).click()
  await expect(group.getByRole('button', { name: 'Đấu giá', exact: true })).toHaveAttribute('aria-current', 'page')
})
