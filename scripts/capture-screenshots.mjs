import { chromium } from 'playwright';
import { resolve } from 'node:path';

const url = 'https://wbapp-uuihe1hxzbznb4yhdzsw0g.apps.workbuddy.host/?sharecode=M5XMG5HBO3';
const out = resolve('docs/assets/screenshots');
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });

await page.goto(url, { waitUntil: 'networkidle' });
await page.waitForTimeout(1500);
await page.screenshot({ path: resolve(out, 'live-home.png'), fullPage: true });

await page.getByRole('button', { name: 'Buy oracle feed under 0.5 USDC' }).click();
await page.locator('button.send').click();
await page.getByText('Purchase confirmed').waitFor({ timeout: 15000 });
await page.waitForTimeout(800);
await page.screenshot({ path: resolve(out, 'live-receipt.png'), fullPage: true });

await page.locator('input').fill('Buy audit lite under 0.1 USDC');
await page.locator('button.send').click();
await page.getByText('Purchase rejected').waitFor({ timeout: 15000 });
await page.waitForTimeout(800);
await page.screenshot({ path: resolve(out, 'live-rejected.png'), fullPage: true });

await browser.close();
console.log('screenshots captured');
