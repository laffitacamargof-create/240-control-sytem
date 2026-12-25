const { test, expect } = require('@playwright/test');
const { mockGateway, loginAndOpenBusiness } = require('./helpers');

// La revocación real es POST /api/admin/ai-tokens/<id>/revoke y exige dos
// pulsaciones en la misma fila: «Revocar» y después «Confirmar revocación».
async function openAiConnector(page) {
  await loginAndOpenBusiness(page);
  // The launcher is intentionally hidden; Settings opens it programmatically.
  await page.evaluate(() => document.getElementById('cs240AiConnectLink').click());
}

test('AI revoke button does not claim success when server returns success=false', async ({ page }) => {
  await mockGateway(page, async (path, method) => {
    if (path === '/api/admin/ai-tokens' && method === 'GET') {
      return { tokens: [{ id: 'fake-grant', label: 'AI de prueba', scopes: ['read:catalog'], expires_at: '2099-01-01', revoked_at: null }] };
    }
    if (path === '/api/admin/ai-tokens/fake-grant/revoke' && method === 'POST') {
      return { success: false };
    }
    return undefined;
  });

  await openAiConnector(page);
  const revoke = page.locator('[data-ai-revoke="fake-grant"]');
  await expect(revoke).toBeVisible();
  await revoke.click();
  await expect(revoke).toHaveText('Confirmar revocación');
  await revoke.click();

  await expect(page.locator('#cs240AiStatus')).toContainText('No se pudo revocar');
  await expect(revoke).toBeEnabled();
});

test('AI revoke success is reflected in the connection list', async ({ page }) => {
  let revoked = false;
  await mockGateway(page, async (path, method) => {
    if (path === '/api/admin/ai-tokens' && method === 'GET') {
      return { tokens: revoked ? [] : [{ id: 'fake-grant-success', label: 'AI de prueba', scopes: ['read:catalog'], expires_at: '2099-01-01', revoked_at: null }] };
    }
    if (path === '/api/admin/ai-tokens/fake-grant-success/revoke' && method === 'POST') {
      revoked = true;
      return { success: true };
    }
    return undefined;
  });

  await openAiConnector(page);
  const revoke = page.locator('[data-ai-revoke="fake-grant-success"]');
  await expect(revoke).toBeVisible();
  await revoke.click();
  await expect(revoke).toHaveText('Confirmar revocación');
  await revoke.click();

  await expect(page.locator('#cs240AiStatus')).toContainText('Autorización revocada');
  await expect(page.locator('[data-ai-revoke="fake-grant-success"]')).toHaveCount(0);
  await expect(page.locator('#cs240AiTokens')).not.toContainText('Revocado');
});
