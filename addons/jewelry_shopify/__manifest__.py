{
    'name': 'Jewelry Shopify Sync',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'summary': 'Publish jewelry pieces to Shopify, sync free stock, import orders, push fulfilment',
    'depends': ['jewelry_inventory', 'sale_stock'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron.xml',
        'data/server_actions.xml',
        'views/shopify_views.xml',
    ],
    'application': False,
    'installable': True,
}
