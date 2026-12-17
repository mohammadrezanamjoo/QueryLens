// Run against an already-running local workspace with Playwright installed.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser = await chromium.launch({headless:true});
try {
 const page = await browser.newPage();
 const errors = [];
 page.on('pageerror', e => errors.push(e.message));
 await page.goto(process.env.QUERYLENS_URL || 'http://127.0.0.1:5173');
 await page.getByRole('button',{name:'Explore sample plan'}).click();
 await page.getByText('Sample data',{exact:true}).waitFor();
 await page.getByRole('heading',{name:'Large sequential scan'}).waitFor();
 await page.getByRole('button',{name:'Connections',exact:true}).click();
 await page.getByRole('heading',{name:'Add a connection'}).waitFor();
 await page.getByRole('button',{name:'History',exact:true}).click();
 await page.getByRole('heading',{name:'Recent analyses'}).waitFor();
 await page.setViewportSize({width:390,height:844});
 await page.getByRole('button',{name:'Analyzer',exact:true}).click();
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth),true);
 assert.deepEqual(errors,[]);
 console.log('Browser smoke test passed (sample plan, navigation, mobile layout).');
} finally { await browser.close(); }
