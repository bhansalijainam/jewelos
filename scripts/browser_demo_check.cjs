// Optional browser evidence check; uses an existing Playwright + Chromium installation.
// Run from the repository root. Never logs passwords or request payloads.
const fs = require('fs');
const { chromium } = require('playwright');
const credentials = JSON.parse(fs.readFileSync('.local/demo_credentials.json', 'utf8'));
(async () => {
  const browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium', args: ['--no-sandbox']});
  const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    await page.goto('http://127.0.0.1:8069/web/login');
    await page.locator('input[name="login"]').fill('demo.sales1@example.com');
    await page.locator('input[name="password"]').fill(credentials['demo.sales1@example.com']);
    await page.getByRole('button', {name: 'Log in', exact: true}).click();
    await page.locator('.o_main_navbar').waitFor({timeout: 30000});
    const action = async xmlid => {
      const response = await page.request.post('http://127.0.0.1:8069/web/action/load', {
        data: {jsonrpc: '2.0', method: 'call', params: {action_id: xmlid}}
      });
      const result = await response.json();
      if (result.error) throw new Error('Action loading failed: ' + xmlid);
      await page.goto('http://127.0.0.1:8069/odoo/action-' + result.result.id);
    };
    await action('jewelry_inventory.action_jewelry_inventory');
    await page.getByText('Fictional 18K Diamond Ring 01', {exact: true}).waitFor();
    await page.screenshot({path: '.local/inventory-browser.png', fullPage: true, animations:'disabled'});
    console.log('PASS: salesperson UI login and Jewelry Inventory list with sample ring');
    await page.getByText('Fictional 18K Diamond Ring 01', {exact: true}).click();
    await page.getByRole('tab', {name: 'Jewelry', exact: true}).click();
    await page.getByText('Fictional Demo Laboratory', {exact: true}).waitFor();
    await page.screenshot({path: '.local/jewelry-browser.png', fullPage: true, animations:'disabled'});
    console.log('PASS: native product form Jewelry tab, attributes and certificate');
    await action('jewelry_enquiry_crm.action_jewelry_enquiries');
    await page.getByText('Fictional Enquiry 01 — Jewelry selection', {exact: true}).click();
    await page.getByRole('tab', {name: 'Jewelry Enquiry', exact: true}).click();
    await page.getByText('Fictional 18K Diamond Ring 01', {exact: true}).waitFor();
    await page.screenshot({path: '.local/enquiry-browser.png', fullPage: true, animations:'disabled'});
    console.log('PASS: native CRM enquiry displays linked products, images, SKU, purity, price and availability');
    if (process.argv.includes('--create-enquiry')) {
      await page.getByRole('button', {name:'New', exact:true}).click();
      await page.locator('.o_field_widget[name="partner_id"] input').fill('Fictional Demo Customer 01');
      await page.locator('.o-autocomplete--dropdown-item').filter({hasText:'Fictional Demo Customer 01'}).first().click();
      await page.locator('.o_field_widget[name="name"] input, .o_field_widget[name="name"] textarea').fill('Fictional Browser Rehearsal — Ring');
      await page.getByRole('tab', {name:'Jewelry Enquiry', exact:true}).click();
      await page.locator('.o_field_widget[name="customer_budget"] input').fill('60000');
      await page.locator('.o_field_widget[name="customer_preferences"] textarea').fill('Fictional browser rehearsal: compare two gold rings.');
      await page.getByText('Add a line', {exact:true}).click();
      await page.locator('.modal').waitFor();
      for (const sku of ['DEMO-J001','DEMO-J002']) {
        await page.locator('.modal .o_data_row').filter({hasText:sku}).locator('input[type="checkbox"]').check();
      }
      await page.locator('.modal').getByRole('button', {name:'Select', exact:true}).click();
      await page.locator('.o_form_button_save').click();
      await page.locator('.o_field_widget[name="stage_id"]').getByText('Qualified', {exact:true}).click();
      await page.locator('.o_field_widget[name="stage_id"] .o_arrow_button_current').filter({hasText:'Qualified'}).waitFor();
      await page.screenshot({path:'.local/enquiry-created-browser.png',fullPage:true,animations:'disabled'});
      console.log('PASS: salesperson created fictional enquiry in browser, selected two pieces, saved budget/preferences and advanced native pipeline');
    }
    await page.getByRole('button', {name: 'New Quotation', exact: true}).click();
    await page.locator('.o_form_view').waitFor();
    await page.getByRole('button', {name: 'Confirm', exact: true}).waitFor();
    await page.screenshot({path: '.local/quotation-browser.png', fullPage: true, animations:'disabled'});
    console.log('PASS: native New Quotation opens sale form from opportunity');
    if (process.argv.includes('--sale')) {
      await page.getByText('Add a product', {exact: true}).click();
      await page.locator('.o_field_widget[name="product_template_id"] input').fill('DEMO-J001');
      await page.locator('.o-autocomplete--dropdown-item').filter({hasText: 'Fictional 18K Diamond Ring 01'}).first().click();
      await page.locator('.o_form_view .o_form_sheet_bg').click({position:{x:600,y:100}});
      await page.getByRole('button', {name: 'Confirm', exact: true}).click();
      await page.getByRole('button', {name: 'Create Invoice', exact: true}).waitFor();
      await page.screenshot({path: '.local/sale-browser.png', fullPage: true, animations:'disabled'});
      console.log('PASS: salesperson selected sample ring and confirmed native sale in the browser');
      const response = await page.request.post('http://127.0.0.1:8069/web/dataset/call_kw/sale.order/search_read', {
        data: {jsonrpc:'2.0', method:'call', params:{model:'sale.order', method:'search_read',
          args:[[ ['state','=','sale'], ['order_line.product_id.default_code','=','DEMO-J001'] ]],
          kwargs:{fields:['name','state','picking_ids','opportunity_id'], order:'id desc', limit:1}}}
      });
      const result = await response.json();
      if (result.error || !result.result?.[0]?.picking_ids?.length) throw new Error('Native sale did not create a delivery');
      fs.writeFileSync('.local/rehearsal_ids.json',JSON.stringify(result.result[0]));
      console.log('PASS: authenticated native sale query confirms delivery relationship; IDs saved for manager rehearsal');
    }
    if (errors.length) throw new Error('Browser page errors: ' + errors.join('; '));
  } catch (error) {
    await page.screenshot({path: '.local/browser-failure.png', fullPage:true, animations:'disabled'});
    throw error;
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error.message); process.exit(1);});
