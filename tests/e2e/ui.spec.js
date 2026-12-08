const { test, expect } = require('@playwright/test');

test('loads the 240 Control System access screen without browser exceptions', async ({ page }) => {
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));

  await page.goto('/');
  await expect(page).toHaveTitle(/240 Control System/i);
  await expect(page.locator('#loginVeil')).toBeVisible();
  await expect(page.locator('#loginForm')).toBeVisible();
  await expect(page.locator('#loginUser')).toBeVisible();
  await expect(page.locator('#loginPassword')).toBeVisible();

  expect(pageErrors, 'uncaught browser exceptions').toEqual([]);
});

test('keeps the access screen within a mobile viewport', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('#loginForm')).toBeVisible();

  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth
  }));

  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport + 1);
});
