{
    'name': 'Jewelry Repairs',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'summary': 'Repairs intake: job ticket, karigar round trip, weight check, invoice, delivery',
    'depends': ['repair', 'jewelry_inventory', 'sale_management', 'account', 'sale'],
    'data': [
        'security/ir.model.access.csv',
        'data/repair_data.xml',
        'report/repair_ticket.xml',
        'views/repair_views.xml',
    ],
    'installable': True,
}
