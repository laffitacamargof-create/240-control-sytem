// Mocks del gateway y acceso real por la pantalla de entrada.
// Por diseño nada se abre con una sesión anterior: primero «Acceder al
// sistema» con la contraseña del negocio y después escoger establecimiento del negocio.
// Sembrar un token en localStorage no autentica (authToken arranca vacío
// y setAccessGranted(false) al cargar), así que los specs hacen el flujo
// completo igual que un usuario.
async function mockGateway(page, extra) {
  await page.route('**/functions/v1/cs240-api**', async route => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.searchParams.get('path');
    const method = request.method();
    let body = {};
    if (extra) {
      const handled = await extra(path, method);
      if (handled !== undefined) body = handled;
      else body = defaultBody(path);
    } else {
      body = defaultBody(path);
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
  });
}

function defaultBody(path) {
  if (path === '/api/health') return { ok: true, version: 'qa' };
  if (path === '/api/auth/login') {
    return { access_token: 'qa-session', businesses: [{ id: 'qa-business', name: 'Negocio QA' }] };
  }
  if (path === '/api/auth/select-business') return { success: true };
  if (path === '/api/auth/businesses') return { businesses: [{ id: 'qa-business', name: 'Negocio QA' }] };
  if (path === '/api/auth/me') {
    return { user: { username: 'qa-owner', admin: true }, business_selected: true, selected_business_id: 'qa-business' };
  }
  if (path === '/api/auth/logout') return { success: true };
  if (path === '/api/dashboard') return { products: 0, sales_count: 0, sales_total: 0, stock_units: 0 };
  if (path === '/api/legacy/status') return { ready: true, table_count: 0, imported: false, already_current: true };
  if (path === '/api/modules') return [];
  if (path === '/api/business/interface') return { mode: 'standard' };
  return {};
}

async function loginAndOpenBusiness(page) {
  const { expect } = require('@playwright/test');
  await page.goto('/');
  await expect(page.locator('#loginForm')).toBeVisible();
  await page.locator('#loginUser').fill('cadena-qa');
  await page.locator('#loginPassword').fill('qa-password');
  await page.locator('#loginForm button[type="submit"], #loginForm input[type="submit"]').first().click();
  const choice = page.locator('#businessChoices button', { hasText: 'Negocio QA' });
  await expect(choice).toBeVisible();
  await choice.click();
  await expect(page.locator('#loginVeil')).toBeHidden();
  await expect(page.locator('#businessVeil')).toBeHidden();
  await expect(page.locator('#settingsButton')).toBeVisible();
}

module.exports = { mockGateway, loginAndOpenBusiness };
