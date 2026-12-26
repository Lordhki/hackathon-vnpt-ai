import { expect, test } from '@playwright/test'

test('BidTwin R2 giữ căn cứ gốc, so danh mục và áp lịch', async ({ page }) => {
  await page.goto('/du-thau/danh-muc')
  await page.getByRole('button', { name: /Dữ liệu chung/ }).click()
  await expect(page.getByText(/500 gói · 42 đang mở · 7 ứng viên · 0 đủ/)).toBeVisible()
  const first = page.getByRole('row').filter({ hasText: 'DEMO2-0001/01' })
  await first.getByText('Xem căn cứ').click()
  await expect(first).toContainText('HD01 chưa xác minh')
  await expect(first).toContainText('Thiếu số ngày hiệu lực')
  await page.getByRole('checkbox', { name: /Mô phỏng có giả định/ }).check()
  const scope = page.getByLabel('Phạm vi ngành')
  await scope.selectOption('selected')
  await page.getByRole('checkbox', { name: 'Y tế', exact: true }).check()
  await page.getByLabel('CNTT và viễn thông', { exact: true }).check()
  await page.getByRole('button', { name: 'Chạy BidTwin' }).click()
  await expect(page.getByText(/12 ứng viên/)).toBeVisible()
  await scope.selectOption('all')
  await page.getByLabel('Tối đa hóa').selectOption('count')
  const run = page.getByRole('button', { name: 'Chạy BidTwin' })
  await run.click()
  await expect(page.getByRole('heading', { name: 'Đề xuất 9 gói' })).toBeVisible()
  await expect(page.getByRole('row', { name: /Số gói 9 7/ })).toBeVisible()
  await expect(first).toContainText('Gốc · Cần xác minh')
  await page.getByText(/Lịch chuẩn bị/).click()
  await page.getByLabel('Nhập giờ từng ngày').check()
  await page.getByLabel('Giới hạn giờ').fill('0')
  await run.click()
  await expect(page.getByRole('alert')).toContainText('tổng giờ')
  await page.getByLabel('Nhập giờ từng ngày').uncheck()
  await run.click()
  await expect(page.getByRole('heading', { name: 'Danh mục rỗng' })).toBeVisible()
  await expect(page.getByText(/Bớt DEMO2/)).toBeVisible()
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.getByRole('button', { name: /Mô phỏng A–D/ }).click()
  await expect(page.getByText('A + B', { exact: true }).first()).toBeVisible()
})

test('TV1 đối chiếu giấy tờ, xác nhận, chạy danh mục và vô hiệu hóa dự toán cũ', async ({ page, request }) => {
  const root = '/api/bid-workspace'
  const scenario = await (await request.post('/api/r2/portfolio/workspace', { data: {} })).json()
  const year = Number(scenario.today.slice(0, 4))
  await request.put(root + '/profile', { data: { focus: 'Hàng hóa' } })
  const proofs = []
  for (const body of [
    { requirement: 'revenue', title: 'Báo cáo kiểm thử', year: year - 1, value_vnd: 1400000 },
    { requirement: 'contract', title: 'Nghiệm thu kiểm thử', accepted_on: (year - 1) + '-12-01', value_vnd: 2000000 },
  ]) {
    const doc = await (await request.post(root + '/proofs', { data: body })).json()
    const url = root + '/proofs/' + doc.id
    const file = await (await request.put(url + '/file?name=case.pdf&revision=' + doc.revision,
      { data: Buffer.from('%PDF-1.4\n' + body.requirement) })).json()
    const confirmed = await request.put(url + '/status', { data: { status: 'confirmed', by: 'E2E', revision: file.revision } })
    expect(confirmed.ok()).toBeTruthy()
    proofs.push(await confirmed.json())
  }
  await page.goto('/du-thau/danh-muc')
  await page.getByRole('button', { name: 'Dữ liệu thật' }).click()
  await expect(page.getByText('Danh mục rỗng')).toBeVisible()
  await page.getByText('Điều kiện và minh chứng').click()
  await expect(page.getByText('Báo cáo kiểm thử')).toBeVisible()
  await expect(page.getByText('Biểu mẫu ghi không yêu cầu', { exact: false })).toBeVisible()
  const path = root + '/IB-E2E/01'
  const analysis = await (await request.get(path + '/analysis?saved_only=true')).json()
  for (const check of analysis.requirements) {
    const saved = await request.put(path + '/requirements/' + check.key,
      { data: { fingerprint: analysis.base_fingerprint, note: 'Đối chiếu trên bản 01' } })
    expect(saved.ok()).toBeTruthy()
  }
  const run = page.getByRole('button', { name: /Đối chiếu và chạy/ })
  await run.click()
  await expect(page.getByText('IB-E2E/01 · Đạt')).toBeVisible()
  await page.getByText('Điều kiện và minh chứng').click()
  await expect(page.getByText('Nhân sự chủ chốt · Không áp dụng')).toBeVisible()
  await page.getByLabel('Vốn đội (VND)').fill('50')
  await page.getByText('Lịch giờ của đội').click()
  await page.getByLabel('Ngày 1', { exact: true }).fill(scenario.today)
  await page.getByLabel('Giờ trống 1').fill('4')
  await page.getByLabel('Giờ chuẩn bị gói').fill('4')
  await page.getByLabel('Vốn gói (VND)').fill('50')
  await run.click()
  await expect(page.getByText('Đề xuất 1 gói')).toBeVisible()
  await request.put(root + '/proofs/' + proofs[0].id + '/status',
    { data: { status: 'retired', by: 'E2E', revision: proofs[0].revision } })
  await run.click()
  await expect(page.getByText('Danh mục rỗng')).toBeVisible()
  await expect(page.getByText(/Dự toán không khớp/)).toBeVisible()
})
