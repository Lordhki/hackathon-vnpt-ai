import { expect, test } from '@playwright/test'
import { readFile } from 'node:fs/promises'

test('Tổng quan đổi kỳ và đối chiếu số với đúng bản HSMT tải về', async ({ page, request }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Tổng quan', exact: true })).toBeVisible()
  const capture = process.env.BIDSPHERE_SCREENSHOT_DIR
  if (capture) {
    await expect(page.getByRole('link', { name: /HSMT mới/ })).toBeVisible()
    await page.screenshot({ path: capture + '/tong-quan-1440.png', animations: 'disabled' })
  }
  await page.getByLabel('Kỳ quan sát').selectOption('7')
  const data = await (await request.get('/api/r2/overview?days=7')).json()
  const newDocs = page.getByRole('link', { name: /HSMT mới/ })
  await expect(newDocs.locator('strong')).toHaveText(String(data.new))
  await newDocs.click()
  const source = page.locator('#nguon')
  await expect(source).toContainText(data.new + ' hồ sơ')
  const file = source.getByRole('link', { name: /./ }).filter({ hasNotText: 'Đóng danh sách' }).first()
  const href = await file.getAttribute('href')
  const download = page.waitForEvent('download')
  await file.click()
  const saved = await download
  const [code, version] = href!.split('/').slice(-3, -1)
  expect(await readFile((await saved.path())!, 'utf8')).toContain(code + '/' + version)
  await page.reload()
  await expect(source).toContainText(data.new + ' hồ sơ')
})

test('Các nhóm số mở đúng danh sách trên điện thoại và desktop', async ({ page, request }) => {
  const overview = await (await request.get('/api/r2/overview')).json()
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/tong-quan')
  await page.getByRole('button', { name: 'Bật chế độ tối' }).click()
  if (process.env.BIDSPHERE_SCREENSHOT_DIR) {
    await expect(page.getByRole('link', { name: /HSMT mới/ })).toBeVisible()
    await page.screenshot({
      path: process.env.BIDSPHERE_SCREENSHOT_DIR + '/tong-quan-390.png',
      fullPage: true,
    })
  }
  for (const [label, count] of [
    ['Gợi ý cho đội', overview.matches],
    ['Hồ sơ y tế mới', overview.medical],
    ['Sắp đóng thầu', overview.due.length],
  ] as const) {
    await page.getByRole('link', { name: new RegExp(label) }).click()
    await expect(page.locator('#nguon')).toContainText(count + ' hồ sơ')
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  }
  await page.getByRole('link', { name: /Model và mặt hàng/ }).click()
  await expect(page.locator('#nguon li')).toHaveCount(overview.models)
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.getByRole('link', { name: /Tài sản đấu giá/ }).click()
  await expect(page.locator('#nguon li')).toHaveCount(overview.assets)
  await page.getByRole('button', { name: 'Tháng ' + overview.trend[1].month }).click()
  await page.getByRole('link', { name: 'Xem hồ sơ tháng này' }).click()
  await expect(page.locator('#nguon')).toContainText(overview.trend[1].count + ' hồ sơ')
})

test('Tổng quan báo lỗi, thử lại và đọc được kỳ trống', async ({ page }) => {
  await page.route(
    '**/api/r2/overview?*',
    (r) => r.fulfill({ status: 503, json: { detail: 'Thiếu dữ liệu thử' } }),
    { times: 1 },
  )
  await page.goto('/')
  await expect(page.getByRole('alert')).toContainText('Thiếu dữ liệu thử')
  await page.getByRole('button', { name: 'Thử lại' }).click()
  await expect(page.getByRole('heading', { name: 'Toàn cảnh đấu thầu' })).toBeVisible()
  await page.goto('/tong-quan?view=month&month=1900-01')
  await expect(page.locator('#nguon')).toContainText('0 hồ sơ')
})
