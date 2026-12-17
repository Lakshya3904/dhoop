import { expect, test } from '@playwright/test'
import { readFile } from 'node:fs/promises'

test.beforeEach(async ({ page }) => {
    await page.goto('/')
    await expect(
        page.getByRole('heading', { name: 'Courtyard sunlight' })
    ).toBeVisible()
})

test('sunlight timeline updates the actual geometry', async ({ page }) => {
    const slider = page.getByRole('slider', { name: 'Simulation time' })
    const shadow = page.locator('.courtyard polygon').first()

    const before = await shadow.getAttribute('points')

    await slider.focus()
    await slider.press('End')

    await expect(page.locator('.time-title strong')).toHaveText('12:00')
    await expect(shadow).not.toHaveAttribute('points', before!)

    await slider.press('Home')
    await expect(page.locator('.time-title strong')).toHaveText('09:00')
})

test('seat closure repairs the schedule and reports impact', async ({ page }) => {
    await page.getByRole('button', { name: /^S04,/ }).click()

    await expect(page.getByLabel('Choose a seat')).toHaveValue('S04')

    await page.getByRole('button', { name: 'Close seat & repair' }).click()

    await expect(
        page.getByRole('heading', { name: 'Schedule repaired' })
    ).toBeVisible()

    await expect(page.locator('.repair-summary strong'))
        .toHaveText('21 future appointments preserved')

    await expect(
        page.getByRole('button', { name: /^S04, accessible, closed/ })
    ).toBeVisible()

    await page.getByRole('button', { name: 'Impact report', exact: true }).click()

    await expect(
        page.getByRole('heading', { name: 'Impact of adaptive rescheduling' })
    ).toBeVisible()

    await expect(page.locator('.latest-repair'))
        .toContainText('24 of 24 residents accommodated')

    await page.getByRole('button', { name: 'Sunlight planner', exact: true }).click()
    await page.getByRole('button', { name: 'Reopen seat & repair' }).click()

    await expect(
        page.getByRole('button', { name: 'Close seat & repair' })
    ).toBeEnabled()
})

test('schedule search and CSV export work', async ({ page }) => {
    await page.getByRole('button', { name: 'Daily schedule', exact: true }).click()

    await expect(
        page.getByRole('heading', { name: '24 scheduled · 0 unassigned' })
    ).toBeVisible()

    const search = page.getByRole('textbox', { name: 'Search residents' })

    await search.fill('Meera')
    await expect(page.locator('tbody tr')).toHaveCount(1)
    await expect(page.locator('tbody')).toContainText('Meera')

    await search.clear()
    await expect(page.locator('tbody tr')).toHaveCount(24)

    const [download] = await Promise.all([
        page.waitForEvent('download'),
        page.getByRole('button', { name: 'Export CSV' }).click()
    ])

    expect(download.suggestedFilename()).toBe('dhoop-schedule.csv')

    const csv = await readFile(await download.path(), 'utf8')
    expect(csv).toContain('Meera')
    expect(csv.trim().split('\n')).toHaveLength(25)
})

test('resident constraints affect the generated schedule', async ({ page }) => {
    await page.getByRole('button', { name: 'Residents', exact: true }).click()

    await page.getByLabel('Meera maximum walking distance').fill('0')

    await expect(page.getByRole('status')).toContainText('unsaved changes')

    await page.getByRole('button', { name: 'Apply edits & plan' }).click()

    await expect(
        page.getByRole('heading', { name: 'Courtyard sunlight' })
    ).toBeVisible()

    await page.getByRole('button', { name: 'Daily schedule', exact: true }).click()
    await page.getByRole('checkbox', { name: 'Unassigned only' }).check()

    await expect(
        page.locator('tbody tr').filter({ hasText: 'Meera' })
    ).toContainText('Walking distance exceeds limit')
})

test('layout edits are sent to the simulation backend', async ({ page }) => {
    await page.getByRole('button', { name: 'Layout editor' }).click()

    await page.getByLabel('Main residence height').fill('3')

    const responsePromise = page.waitForResponse(response =>
        response.url().endsWith('/api/plans')
        && response.request().method() === 'POST'
    )

    await page.getByRole('button', { name: 'Apply edits & plan' }).click()

    const response = await responsePromise
    expect(response.status()).toBe(201)

    const result = await response.json()
    expect(result.scenario.courtyard.obstacles[0].height).toBe(3)

    await expect(
        page.getByRole('heading', { name: 'Courtyard sunlight' })
    ).toBeVisible()
})

test('invalid layouts produce a recoverable error', async ({ page }) => {
    await page.getByRole('button', { name: 'Layout editor' }).click()

    await page.getByLabel('Courtyard width (m)').fill('1')
    await page.getByRole('button', { name: 'Apply edits & plan' }).click()

    await expect(page.getByRole('alert'))
        .toContainText('Unable to complete request')

    await page.getByRole('button', { name: 'Discard edits' }).click()
    await expect(page.getByLabel('Courtyard width (m)')).toHaveValue('24')
})

test('late arrival triggers adaptive rescheduling', async ({ page }) => {
    await page.getByRole('button', { name: 'Residents', exact: true }).click()

    await page.getByLabel('Resident', { exact: true }).selectOption('R001')
    await page.getByLabel('Revised arrival').fill('09:40')

    const responsePromise = page.waitForResponse(response =>
        response.url().endsWith('/repair')
        && response.request().method() === 'POST'
    )

    await page.getByRole('button', { name: 'Repair schedule', exact: true }).click()

    const response = await responsePromise
    expect(response.status()).toBe(200)

    const result = await response.json()

    const assignment = result.schedule.assignments.find(
        (item: { resident_id: string }) => item.resident_id === 'R001'
    )

    if (assignment) {
        expect(assignment.start).toBeGreaterThanOrEqual(580)
    } else {
        expect(result.schedule.unassigned.some(
            (item: { resident_id: string }) => item.resident_id === 'R001'
        )).toBe(true)
    }

    expect(result.version).toBe(2)
    await expect(page.getByRole('status')).toContainText('Revision 2')
})

test('restricted and large scenarios load correctly', async ({ page }) => {
    await page.getByLabel('Scenario', { exact: true }).selectOption('constrained')

    await expect(page.locator('.metrics-strip'))
        .toContainText('19 / 24')

    await page.getByRole('button', { name: 'Daily schedule', exact: true }).click()
    await page.getByRole('checkbox', { name: 'Unassigned only' }).check()

    await expect(page.locator('tbody tr')).toHaveCount(5)

    await page.getByLabel('Scenario', { exact: true }).selectOption('large')

    await expect(
        page.getByRole('heading', { name: '91 scheduled · 9 unassigned' })
    ).toBeVisible()
})

test('mobile layout remains usable', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })

    await expect(page.getByRole('slider', {
        name: 'Simulation time'
    })).toBeVisible()

    const overflow = await page.evaluate(() =>
        document.documentElement.scrollWidth > window.innerWidth + 1
    )

    expect(overflow).toBe(false)

    await page.getByRole('button', { name: 'Daily schedule', exact: true }).click()

    await expect(
        page.getByRole('heading', { name: '24 scheduled · 0 unassigned' })
    ).toBeVisible()
})
