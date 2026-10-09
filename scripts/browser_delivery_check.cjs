// Validate the explicitly identified fictional rehearsal delivery and native quotation PDF.
const fs = require('fs');
const {chromium} = require('playwright');
const credentials = JSON.parse(fs.readFileSync('.local/demo_credentials.json', 'utf8'));
const order = JSON.parse(fs.readFileSync('.local/rehearsal_ids.json', 'utf8'));
(async()=>{
  const browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium', args:['--no-sandbox']});
  const page = await browser.newPage({viewport:{width:1440,height:1000}});
  try {
    await page.goto('http://127.0.0.1:8069/web/login');
    await page.locator('input[name="login"]').fill('demo.manager@example.com');
    await page.locator('input[name="password"]').fill(credentials['demo.manager@example.com']);
    await page.getByRole('button',{name:'Log in',exact:true}).click();
    await page.locator('.o_main_navbar').waitFor();
    const response = await page.request.post('http://127.0.0.1:8069/web/action/load', {data:{jsonrpc:'2.0',method:'call',params:{action_id:'sale.action_orders'}}});
    const action = (await response.json()).result;
    await page.goto(`http://127.0.0.1:8069/odoo/action-${action.id}/${order.id}`);
    await page.getByRole('button',{name:/Delivery/}).click();
    await page.getByRole('button',{name:'Validate',exact:true}).waitFor();
    await page.screenshot({path:'.local/delivery-before-browser.png',fullPage:true});
    await page.getByRole('button',{name:'Validate',exact:true}).click();
    await page.locator('.o_field_statusbar').getByText('Done',{exact:true}).waitFor();
    await page.screenshot({path:'.local/delivery-browser.png',fullPage:true});
    console.log('PASS: manager opened native Delivery and validated handover in the browser (Done)');
    const pdf = await page.request.get(`http://127.0.0.1:8069/report/pdf/sale.report_saleorder/${order.id}`);
    const bytes = await pdf.body();
    if (!pdf.ok() || bytes.subarray(0,4).toString() !== '%PDF') throw new Error('Native quotation PDF did not render');
    fs.writeFileSync('.local/quotation-rehearsal.pdf',bytes);
    console.log('PASS: native quotation/order PDF rendered (%PDF verified)');
  } catch(error) {
    await page.screenshot({path:'.local/delivery-failure.png',fullPage:true});
    throw error;
  } finally {await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
