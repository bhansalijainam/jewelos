{
    'name': 'Jewelry Counter (POS)',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'summary': 'Showroom counter billing at the tag price, with jewellery details on POS tiles',
    'depends': ['jewelry_inventory', 'jewelry_shopify', 'point_of_sale'],
    'data': [
        'views/daily_sales_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'jewelry_pos/static/src/**/*',
        ],
    },
    'installable': True,
}
