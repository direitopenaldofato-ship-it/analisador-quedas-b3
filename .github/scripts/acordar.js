// Abre o app como um visitante, para o Streamlit Community Cloud não colocá-lo para dormir por falta de uso
// (e acorda o app, se ele já estiver dormindo). Uso: node acordar.js URL
const { chromium } = require('playwright');

(async () => {
  const url = process.argv[2];
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  const inicio = Date.now();
  await page.goto(url, { timeout: 120000, waitUntil: 'domcontentloaded' });
  let acordou = false;
  for (let i = 0; i < 90; i++) {                       // até 6 minutos
    const botao = page.getByRole('button', { name: /get this app back up/i });
    if (await botao.count()) {
      await botao.first().click();
      acordou = true;
      console.log('O app estava dormindo: pedido para acordar enviado.');
    }
    const frame = page.frames().find(f => f.url().includes('/~/+/')) || page.mainFrame();
    if (await frame.locator('[data-testid="stTabs"], [role="tab"]').count()) {
      console.log(`App no ar em ${((Date.now() - inicio) / 1000).toFixed(0)} s${acordou ? ' (acordado agora)' : ''}.`);
      await page.waitForTimeout(20000);                // deixa a primeira execução terminar e aquecer o cache
      await browser.close();
      return;
    }
    await page.waitForTimeout(4000);
  }
  console.error('O app não respondeu em 6 minutos.');
  await page.screenshot({ path: 'acordar.png' });
  await browser.close();
  process.exit(1);
})();
