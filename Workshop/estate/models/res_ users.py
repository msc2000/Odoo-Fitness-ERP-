from odoo import models,fields

class ResUser(models.Model):
    inherit = "res.users"

    property_ids = fields.One2many("estate.property", "salesperson_id")
    
