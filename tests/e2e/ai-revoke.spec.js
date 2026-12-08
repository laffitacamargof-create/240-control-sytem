const { test, expect } = require('@playwright/test');

test('AI revoke button does not claim success when server returns success=false', async ({ page }) => {
  await page.addInitScript(() => sessionStorage.setItem('cs240_access_token', 'qa-session'));

  await page.route('**/functions/v1/cs240-api**', async route => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.searchParams.get('path');
    const method = request.method();
    let body = {};

    if (path === '/api/health') body = { ok: true, version: 'qa' };
    else if (path === '/api/auth/me') body = { user: { username: 'qa-owner', admin: true }, business_selected: true };
    else if (path === '/api/dashboard') body = { products: 0, sales_count: 0, sales_total: 0, stock_units: 0 };
    else if (path === '/api/legacy/status') body = { ready: true, tables: 1 };
    else if (path === '/api/modules') body = [];
    else if (path === '/api/admin/ai-tokens' && method === 'GET') {
      body = { tokens: [{ id: 'fake-grant', label: 'AI de prueba', scopes: ['read:catalog'], expires_at: '2099-01-01', revoked_at: null }] };
    } else if (path === '/api/admin/ai-tokens/fake-grant' && method === 'DELETE') {
      body = { success: false };
    } else {
      body = {};
    }

    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
  });

  page.on('dialog', dialog => dialog.accept());
  await page.goto('/');
  await expect(page.locator('#loginVeil')).toBeHidden();

  // The launcher is intentionally hidden; Settings opens it programmatically.
  await page.evaluate(() => document.getElementById('cs240AiConnectLink').click());
  const revoke = page.locator('[data-ai-revoke="fake-grant"]');
  await expect(revoke).toBeVisible();
  await revoke.click();

  await expect(page.locator('#cs240AiStatus')).toContainText('No se pudo revocar');
  await expect(revoke).toBeEnabled();
});


test('AI revoke success is reflected in the connection list', async ({ page }) => {
  await page.addInitScript(() => sessionStorage.setItem('cs240_access_token', 'qa-session'));
  let revoked = false;

  await page.route('**/functions/v1/cs240-api**', async route => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.searchParams.get('path');
    const method = request.method();
    let body = {};

    if (path === '/api/health') body = { ok: true, version: 'qa' };
    else if (path === '/api/auth/me') body = { user: { username: 'qa-owner', admin: true }, business_selected: true };
    else if (path === '/api/dashboard') body = { products: 0, sales_count: 0, sales_total: 0, stock_units: 0 };
    else if (path === '/api/legacy/status') body = { ready: true, table_count: 0 };
    else if (path === '/api/modules') body = [];
    else if (path === '/api/admin/ai-tokens' && method === 'GET') {
      body = { tokens: [{ id: 'fake-grant-success', label: 'AI de prueba', scopes: ['read:catalog'], expires_at: '2099-01-01', revoked_at: revoked ? '2026-12-08T00:00:00Z' : null }] };
    } else if (path === '/api/admin/ai-tokens/fake-grant-success' && method === 'DELETE') {
      revoked = true;
      body = { success: true };
    }

    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
  });

  page.on('dialog', dialog => dialog.accept());
  await page.goto('/');
  await expect(page.locator('#loginVeil')).toBeHidden();
  await page.evaluate(() => document.getElementById('cs240AiConnectLink').click());

  const revoke = page.locator('[data-ai-revoke="fake-grant-success"]');
  await expect(revoke).toBeVisible();
  await revoke.click();

  await expect(page.locator('#cs240AiStatus')).toContainText('Autorización revocada');
  await expect(page.locator('#cs240AiTokens')).toContainText('Revocado');
  await expect(page.locator('[data-ai-revoke="fake-grant-success"]')).toBeDisabled();
});
