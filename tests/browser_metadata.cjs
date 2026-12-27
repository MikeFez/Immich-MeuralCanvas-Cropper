/* Run with METADATA_BROWSER_FIXTURE=1 python tests/serve_fixture.py. */
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const base = process.env.CROPPER_TEST_URL || 'http://127.0.0.1:5087';
const asset = '11111111-1111-4111-8111-111111111111';

(async () => {
    const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome', headless: true });
    try {
        const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await page.route('https://**', route => route.fulfill({ status: 200, body: '', contentType: 'text/css' }));
        await page.goto(base);
        await page.waitForFunction(() => window.APP_STATE?.initialized);
        await page.locator('#btn-metadata').click();
        await page.locator('.metadata-item').first().waitFor();
        assert.equal(await page.locator('#metadata-modal').isVisible(), true);
        assert.equal(await page.locator('.metadata-item').count(), 1);
        assert.equal(await page.locator('.metadata-previews img').count(), 2);
        assert.match(await page.locator('.metadata-suggestion').innerText(), /A lake beside trees/);
        await page.locator('#metadata-tags').fill('water, sunset');
        await page.locator('#metadata-description').fill('Still water at sunset.');
        await page.locator('#metadata-close').click();
        assert.equal(await page.locator('.confirm-dialog').isVisible(), true);
        await page.locator('.confirm-dialog button').first().click();
        assert.equal(await page.locator('#metadata-modal').isVisible(), true);
        await page.getByRole('button', { name: 'Save edits' }).click();
        await page.waitForFunction(() => document.querySelector('#metadata-tags')?.value === 'water, sunset');
        const images = await (await page.request.get(`${base}/images`)).json();
        const edited = images.find(image => image.asset_id === asset).metadata;
        assert.deepEqual(edited.current.tags, ['water', 'sunset']);
        assert.equal(edited.current.description, 'Still water at sunset.');
        assert.equal(edited.status, 'needs apply');
        assert.equal(edited.manual_hold, true);
        await page.getByRole('button', { name: 'Use suggestion' }).click();
        await page.locator('.confirm-dialog .confirm-ok').click();
        await page.waitForFunction(() => document.querySelector('#metadata-description')?.value === 'A lake beside trees.');
        assert.deepEqual((await (await page.request.get(`${base}/images`)).json())
            .find(image => image.asset_id === asset).metadata.current.tags, ['forest', 'lake']);
        await page.setViewportSize({ width: 390, height: 800 });
        assert.equal(await page.locator('#metadata-detail').isVisible(), true);
        assert.ok(await page.locator('#metadata-description').isVisible());
        assert.deepEqual(errors, []);
        console.log('PASS: Metadata pane previews, edits, suggestion restore, and phone layout');
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
