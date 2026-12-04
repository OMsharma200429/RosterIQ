
import { test, expect, Page } from '@playwright/test';

async function login(page: Page) {
  await page.goto('/');

  await page.locator('#email').fill('admin@rosteriq.demo');
  await page.locator('#password').fill('RosterIQ@2026');

  await page.getByRole('button', { name: 'Sign in' }).click();

  await expect(page.locator('#app')).toBeVisible();
  await expect(
    page.getByRole('heading', { name: /Good morning/i })
  ).toBeVisible();
}

const viewports = [
  { name: 'Small mobile 320px', width: 320, height: 740 },
  { name: 'iPhone width 375px', width: 375, height: 812 },
  { name: 'Tablet width 768px', width: 768, height: 1024 },
];

test.describe('RosterIQ responsive layout', () => {
  for (const viewport of viewports) {
    test(`layout works at ${viewport.name}`, async ({ page }, testInfo) => {
      test.skip(
        testInfo.project.name !== 'chromium',
        'Responsive viewport checks run once in Chromium'
      );

      await page.setViewportSize({
        width: viewport.width,
        height: viewport.height,
      });

      await login(page);

      await expect(page.getByText('Active employees')).toBeVisible();
      await expect(page.locator('.sidebar')).toBeVisible();

      const dimensions = await page.evaluate(() => ({
        viewportWidth: document.documentElement.clientWidth,
        documentWidth: document.documentElement.scrollWidth,
      }));

      expect(
        dimensions.documentWidth,
        `Horizontal overflow at ${viewport.width}px`
      ).toBeLessThanOrEqual(dimensions.viewportWidth);
    });
  }
});
