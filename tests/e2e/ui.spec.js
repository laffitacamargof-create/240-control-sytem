const { test, expect } = require('@playwright/test');

async function mockAuthenticatedSession(page) {
  await page.addInitScript(() => sessionStorage.setItem('cs240_access_token', 'qa-session'));
  await page.route('**/functions/v1/cs240-api**', async route => {
    const url = new URL(route.request().url());
    const path = url.searchParams.get('path');
    let body = {};
    if (path === '/api/health') body = { ok: true, version: 'qa' };
    else if (path === '/api/auth/me') body = { user: { username: 'qa-owner', admin: true }, business_selected: true };
    else if (path === '/api/dashboard') body = { products: 0, sales_count: 0, sales_total: 0, stock_units: 0 };
    else if (path === '/api/legacy/status') body = { ready: true, tables: 0 };
    else if (path === '/api/modules') body = [];
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
  });
}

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
  const dimensions = await page.evaluate(() => ({ viewport: document.documentElement.clientWidth, document: document.documentElement.scrollWidth }));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport + 1);
});

test('settings, theme and logout controls respond without uncaught errors', async ({ page }) => {
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  await mockAuthenticatedSession(page);
  await page.goto('/');
  await expect(page.locator('#loginVeil')).toBeHidden();
  await expect(page.locator('#settingsButton')).toBeVisible();
  await page.locator('#settingsButton').click();
  await expect(page.locator('#settingsScreen')).toHaveClass(/open/);
  const theme = page.locator('#themeSelect');
  if (await theme.count()) {
    await theme.selectOption('dark');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  }
  await page.locator('.settings-back').click();
  await expect(page.locator('#settingsScreen')).not.toHaveClass(/open/);
  await page.locator('#logoutButton').click();
  await expect(page.locator('#loginVeil')).toBeVisible();
  expect(pageErrors, 'uncaught browser exceptions').toEqual([]);
});
