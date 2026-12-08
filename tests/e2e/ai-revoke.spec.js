const { test, expect } = require('@playwright/test');

test('AI revoke button reports an unsuccessful server revocation', async ({ page }) => {
  await page.addInitScript(() => sessionStorage.setItem('cs240_access_token', 'qa-session'));
  await page.route('**/functions/v1/cs240-api**', async route => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.searchParams.get('path');
    if (path === '/api/admin/ai-tokens' && request.method() === 'GET') {
      return route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify({ tokens: [{ id: 'fake-grant', label: 'AI de prueba', scopes: ['read:catalog'], expires_at: '2099-01-01' }] }) });
    }
    if (path === '/api/admin/ai-tokens/fake-grant' && request.method() === 'DELETE') {
      return route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify({ success: false }) });
    }
    return route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ detail: 'QA mock route' }) });
  });
  page.on('dialog', dialog => dialog.accept());
  await page.goto('/');
  await page.locator('#cs240AiConnectLink').click();
  const revoke = page.locator('[data-ai-revoke="fake-grant"]');
  await expect(revoke).toBeVisible();
  await revoke.click();
  await expect(page.locator('#cs240AiStatus')).toContainText('No se pudo revocar');
  await expect(revoke).toBeEnabled();
});
