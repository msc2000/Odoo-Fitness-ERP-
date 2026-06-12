{
    'name': 'Fitness Accounting',
    'version': '1.0',
    'category': 'Accounting',
    'summary': 'Send invoices for fitness memberships',
    'depends': ['fitness', 'account'],
    'application': False,
    'installable': True,
    'data': [
        'views/fitness_member_account_views.xml',
    ],
}
