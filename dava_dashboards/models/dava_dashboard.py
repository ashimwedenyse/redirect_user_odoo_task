from odoo import models, fields


class DavaDashboard(models.Model):
    _name = 'dava.dashboard'
    _description = 'Dava Dashboard placeholder'

    name = fields.Char(string='Name', required=True)
    active = fields.Boolean(string='Active', default=True)
