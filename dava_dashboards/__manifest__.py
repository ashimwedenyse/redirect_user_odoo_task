{
    'name': 'Dava Dashboards',
    'version': '1.0',
    'depends': ['web', 'base'],
    'data': [
        'security/ir.model.access.csv',
        'views/dashboard_views.xml',
        'views/actions.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'dava_dashboards/static/src/js/login_redirect.js',
        ],
    },
    'installable': True,
    'application': True,
}