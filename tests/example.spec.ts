
import { test, expect, Page } from '@playwright/test';

// Reusable login function
async function login(page: Page) {
  await page.goto('/');

  await expect(page.locator('#login')).toBeVisible();

  await page.locator('#email').fill('admin@rosteriq.demo');
  await page.locator('#password').fill('RosterIQ@2026');

  await page.getByRole('button', { name: 'Sign in' }).click();

  await expect(page.locator('#app')).toBeVisible();

  await expect(
    page.getByRole('heading', { name: /Good morning/i })
  ).toBeVisible();
}

test.describe('RosterIQ application', () => {

  // Test 1: Application and API health
  test('loads application and API health', async ({ page, request }) => {
    const response = await request.get('/api/health');

    expect(response.ok()).toBeTruthy();

    const health = await response.json();
    expect(health.status).toBe('ok');

    await page.goto('/');

    await expect(page).toHaveTitle(/RosterIQ/);
    await expect(page.locator('#login')).toBeVisible();
  });

  // Test 2: Login and dashboard
  test('logs in and displays dashboard metrics', async ({ page }) => {
    await login(page);

    await expect(page.getByText('Active employees')).toBeVisible();
    await expect(page.getByText('Active brands')).toBeVisible();
    await expect(page.getByText('Processes', { exact: true })).toBeVisible();
    await expect(page.getByText('Open conflicts')).toBeVisible();
  });

  // Test 3: Employee directory and search
  test('opens employee directory and searches employees', async ({ page }) => {
    await login(page);

    await page.locator('[data-page="employees"]').click();

    await expect(
      page.getByRole('heading', { name: 'Employees' })
    ).toBeVisible();

    const rows = page.locator('#empRows tr');

    await expect(rows.first()).toBeVisible();

    // Get an actual employee name from the first row
    const employeeName = await rows.first().locator('td b').innerText();

    // Search using the actual employee name
    await page.locator('#empSearch').fill(employeeName);

    // Verify the matching employee remains visible
    await expect(rows.first()).toContainText(employeeName);
  });

  // Test 4: Brands and processes
  test('opens brands and processes page', async ({ page }) => {
    await login(page);

    await page.locator('[data-page="brands"]').click();

    await expect(
      page.getByRole('heading', { name: 'Brands & processes' })
    ).toBeVisible();

    await expect(
      page.locator('table tbody tr').first()
    ).toBeVisible();
  });

  // Test 5: Monthly rosters
  test('opens monthly rosters and displays roster history', async ({ page }) => {
    await login(page);

    await page.locator('[data-page="rosters"]').click();

    await expect(
      page.getByRole('heading', { name: 'Monthly rosters' })
    ).toBeVisible();

    await expect(
      page.getByRole('button', { name: 'Generate roster' })
    ).toBeVisible();

    await expect(
      page.getByRole('heading', { name: 'Roster history' })
    ).toBeVisible();
  });

  // Test 6: Leave requests
  test('opens leave requests page', async ({ page }) => {
    await login(page);

    await page.locator('[data-page="leaves"]').click();

    await expect(
      page.getByRole('heading', { name: 'Leave requests' })
    ).toBeVisible();
  });

  // Test 7: Conflict centre
  test('opens conflict centre', async ({ page }) => {
    await login(page);

    await page.locator('[data-page="conflicts"]').click();

    await expect(
      page.getByRole('heading', { name: 'Conflict centre' })
    ).toBeVisible();
  });

  // Test 8: Logout
  test('logs out successfully', async ({ page }) => {
    await login(page);

    await page.locator('#logout').click();

    await expect(page.locator('#login')).toBeVisible();
    await expect(page.locator('#app')).toBeHidden();
  });

});
