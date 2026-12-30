"""Opt-in fictional demo fixture, executed inside an Odoo shell by seed_demo.py."""
import base64
from io import BytesIO

from PIL import Image, ImageDraw
from odoo import Command, fields


def thumbnail(category):
    """A schematic illustration, never a photo of an actual customer's jewelry."""
    image = Image.new('RGB', (256, 256), '#f8f5ef')
    draw = ImageDraw.Draw(image)
    gold = '#b88a28'
    if category == 'ring':
        draw.ellipse((58, 95, 198, 223), outline=gold, width=15)
        draw.polygon([(128, 34), (89, 68), (128, 110), (167, 68)], fill='#cae4ee', outline='#567b8c')
    elif category == 'necklace':
        draw.arc((28, 25, 228, 214), 0, 180, fill=gold, width=10)
        draw.ellipse((109, 175, 147, 226), fill='#5f9d89', outline=gold, width=5)
    elif category == 'bracelet':
        draw.ellipse((28, 69, 228, 186), outline=gold, width=14)
        for x in (65, 105, 145, 185):
            draw.ellipse((x - 9, 71, x + 9, 89), fill='#c6e2ec', outline=gold)
    else:
        for x in (78, 178):
            draw.ellipse((x - 22, 55, x + 22, 95), outline=gold, width=6)
            draw.ellipse((x - 28, 100, x + 28, 192), fill='#c6e2ec', outline=gold, width=6)
    output = BytesIO()
    image.save(output, format='PNG')
    return base64.b64encode(output.getvalue()).decode()


def seed_demo(env, credentials, expected_database='jewelos_demo'):
    """Create once via stable external IDs; a rerun never replenishes sold stock."""
    if env.cr.dbname != expected_database:
        raise RuntimeError('Demo fixture database does not match the explicitly selected target')
    prefix = 'jewelos_demo'

    def ensure(name, model, values):
        record = env.ref(f'{prefix}.{name}', raise_if_not_found=False)
        if record:
            return record, False
        record = env[model].with_context(no_reset_password=True, mail_create_nosubscribe=True,
                                        tracking_disable=True).create(values)
        env['ir.model.data'].create({'module': prefix, 'name': name,
            'model': model, 'res_id': record.id, 'noupdate': True})
        return record, True

    company = env.company
    # Restrict first-time demo configuration to this explicitly disposable database.
    if not env.ref(f'{prefix}.company', raise_if_not_found=False):
        currency = env.ref('base.INR')
        currency.active = True
        company.write({'name': 'JewelOS Fictional Demo', 'currency_id': currency.id,
                       'email': 'fictional.shop@example.com', 'phone': False})
        env['ir.model.data'].create({'module': prefix, 'name': 'company',
            'model': 'res.company', 'res_id': company.id, 'noupdate': True})
    sales_group = env.ref('sales_team.group_sale_salesman')
    users = []
    for index in range(1, 4):
        login = f'demo.sales{index}@example.com'
        user, created = ensure(f'sales_{index}', 'res.users', {
            'name': f'Fictional Demo Sales {index}', 'login': login, 'email': login,
            'password': credentials[login], 'company_id': company.id,
            'company_ids': [Command.set([company.id])],
            'groups_id': [Command.set([sales_group.id])],
        })
        users.append(user)
    manager_login = 'demo.manager@example.com'
    manager, _ = ensure('manager', 'res.users', {
        'name': 'Fictional Demo Manager', 'login': manager_login, 'email': manager_login,
        'password': credentials[manager_login], 'company_id': company.id,
        'company_ids': [Command.set([company.id])],
        'groups_id': [Command.set([env.ref('sales_team.group_sale_manager').id,
            env.ref('stock.group_stock_manager').id, env.ref('product.group_product_manager').id])],
    })
    team, _ = ensure('sales_team', 'crm.team', {'name': 'Fictional Jewelry Demo Team',
        'user_id': manager.id, 'member_ids': [Command.set([user.id for user in users])],
        'company_id': company.id})
    stages = []
    # Reuse native stages. Clean up only earlier fixture-created duplicate stages.
    for index, name in enumerate(('New', 'Qualified', 'Quotation', 'Won')):
        native = env.ref(f'crm.stage_lead{index + 1}')
        identifier = env['ir.model.data'].search([
            ('module', '=', prefix), ('name', '=', f'stage_{index}')], limit=1)
        if identifier:
            previous = env['crm.stage'].browse(identifier.res_id).exists()
            if previous and previous != native:
                native.write({'name': name})
                env['crm.lead'].search([('stage_id', '=', previous.id)]).write({'stage_id': native.id})
                identifier.res_id = native.id
                # Only retire a stage created by this fixture, not native/user records.
                if previous.team_id == team:
                    previous.unlink()
        else:
            native.write({'name': name})
            env['ir.model.data'].create({'module': prefix, 'name': f'stage_{index}',
                'model': 'crm.stage', 'res_id': native.id, 'noupdate': True})
        stages.append(native)
    sources = [ensure(f'source_{i}', 'utm.source', {'name': name})[0]
        for i, name in enumerate(('Fictional Walk-in', 'Fictional Phone', 'Fictional Referral'))]
    pricelist, _ = ensure('pricelist', 'product.pricelist', {'name': 'Fictional Demo INR',
        'currency_id': company.currency_id.id, 'company_id': company.id})
    customers = []
    for index in range(1, 11):
        customer, _ = ensure(f'customer_{index}', 'res.partner', {
            'name': f'Fictional Demo Customer {index:02d}',
            'email': f'fictional.customer{index:02d}@example.com', 'customer_rank': 1,
            'company_id': company.id, 'user_id': users[(index - 1) % 3].id,
            'property_product_pricelist': pricelist.id})
        customers.append(customer)
    warehouse = env['stock.warehouse'].search([('company_id', '=', company.id)], limit=1)
    # The primary demo warehouse reserves at confirmation, matching the runbook.
    warehouse.out_type_id.reservation_method = 'at_confirm'
    products = []
    categories = ['ring'] * 4 + ['necklace'] * 4 + ['bracelet'] * 4 + ['earrings'] * 3
    for index, category in enumerate(categories, 1):
        purity = '18k' if index % 2 else '22k'
        gem = ['diamond', 'none', 'ruby', 'emerald', 'sapphire'][(index - 1) % 5]
        name = f'Fictional {purity.upper()} {gem.title() if gem != "none" else "Plain"} {category.title()} {index:02d}'
        product, created = ensure(f'product_{index}', 'product.product', {
            'name': name, 'default_code': f'DEMO-J{index:03d}', 'barcode': f'DEMO-ITEM-{index:04d}',
            'type': 'consu', 'is_storable': True, 'sale_ok': True, 'purchase_ok': True,
            'company_id': company.id, 'jewelry_category': category, 'metal_type': 'gold',
            'purity': purity, 'gross_weight': 5.2 + (index - 1),
            'net_metal_weight': 4.8 + (index - 1), 'gemstone_type': gem,
            'gemstone_carat': 0.5 if gem != 'none' else 0,
            'certificate_number': f'FICTIONAL-CERT-{index:03d}' if gem != 'none' else False,
            'certificate_authority': 'Fictional Demo Laboratory' if gem != 'none' else False,
            'list_price': 45000 + (index - 1) * 3500, 'standard_price': 30000 + (index - 1) * 2000,
            'taxes_id': [Command.clear()], 'supplier_taxes_id': [Command.clear()],
            'image_1920': thumbnail(category),
        })
        if created:
            # Use an auditable native inventory adjustment for opening stock.
            quant = env['stock.quant'].with_context(inventory_mode=True).create({
                'product_id': product.id, 'location_id': warehouse.lot_stock_id.id,
                'inventory_quantity': 1})
            quant.action_apply_inventory()
        products.append(product)
    for index in range(1, 13):
        ensure(f'enquiry_{index}', 'crm.lead', {
            'name': f'Fictional Enquiry {index:02d} — Jewelry selection', 'type': 'opportunity',
            'partner_id': customers[(index - 1) % 10].id,
            'user_id': users[(index - 1) % 3].id, 'team_id': team.id,
            # Stage cycles independently of salesperson so every pipeline shows spread.
            'company_id': company.id, 'stage_id': stages[((index - 1) // 3) % 3].id,
            'expected_revenue': 60000 + (index - 1) * 5000, 'priority': str((index - 1) % 3),
            'source_id': sources[(index - 1) % 3].id,
            'customer_budget': 60000 + (index - 1) * 5000,
            'next_followup_date': fields.Date.today(),
            'customer_preferences': 'Fictional demo: compare style, metal and price; no real customer requirements.',
            'interested_product_ids': [Command.set([products[(index - 1) % 15].id,
                products[index % 15].id])],
        })
    if 'pos.config' in env:
        # Showroom counter (jewelry_pos): a cash-only POS selling the fictional pieces.
        cash_journal = env['account.journal'].search(
            [('type', '=', 'cash'), ('company_id', '=', company.id)], limit=1)
        if cash_journal:
            cash, _ = ensure('pos_cash', 'pos.payment.method', {
                'name': 'Cash', 'journal_id': cash_journal.id, 'company_id': company.id})
            ensure('pos_showroom', 'pos.config', {
                'name': 'Fictional Showroom', 'company_id': company.id,
                'payment_method_ids': [Command.set([cash.id])]})
        for product in products:
            if not product.available_in_pos:
                product.available_in_pos = True
    if 'is_karigar' in env['res.partner']._fields:
        # Repairs intake (jewelry_repair): one ticket just received, one at the karigar.
        karigar, _ = ensure('karigar_1', 'res.partner', {
            'name': 'Fictional Karigar Workshop', 'is_karigar': True,
            'email': 'fictional.karigar@example.com', 'company_id': company.id})
        for index, (status, issue, weight) in enumerate([
                ('received', 'Fictional: loose stone on a ring, check all prongs', 5.200),
                ('at_karigar', 'Fictional: resize ring from 12 to 14', 6.200)], 1):
            repair, created = ensure(f'repair_{index}', 'repair.order', {
                'partner_id': customers[index - 1].id, 'issue_description': issue, 'weight_in_g': weight,
                'estimate_amount': 1500 * index, 'karigar_id': karigar.id, 'company_id': company.id,
                'schedule_date': fields.Datetime.now()})
            if created and status == 'at_karigar':
                repair.action_send_to_karigar()
    env.cr.commit()
    print('PASS: fictional fixtures present: 15 jewelry products, 10 customers, 12 enquiries, 3 salespeople and 1 manager; sold stock not reset')
