# -*- coding: utf-8 -*-
{
    'name': 'Business Document Studio',
    'version': '1.0.0',
    'category': 'Document Management',
    'summary': 'All-in-One Drag & Drop Designer for Invoices, Sales Orders, Delivery Slips, Labels & Custom Reports',
    'description': """
Business Document Studio
========================
Design headers, footers, tables, and themes without XML. Create pixel-perfect business documents with a drag-and-drop designer.
""",
    'author': 'IT Artificer',
    'depends': ['base', 'web', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/default_themes_data.xml',
        'data/default_templates_data.xml',
        'wizards/branding_wizard_views.xml',
        'views/doc_template_views.xml',
        'views/report_templates.xml',
        'views/document_studio_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'business_doc_studio/static/src/css/document_studio.css',
            'business_doc_studio/static/src/js/theme_editor.js',
            'business_doc_studio/static/src/js/widget_properties.js',
            'business_doc_studio/static/src/js/document_studio.js',
        ],
        'web.report_assets_common': [
            'business_doc_studio/static/src/css/print_layout.css',
        ],
    },
    'license': 'OPL-1',
    'price': 79.00,
    'currency': 'USD',
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
