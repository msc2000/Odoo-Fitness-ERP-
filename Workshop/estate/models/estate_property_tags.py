from odoo import api, models, fields

class EstatePropertyTag(models.Model):
    _name = "estate.property.tag"
    _description = "Estate Property Tags"

    name = fields.Char(required=True)

    _sql_constraints = [
        ('estate_property_tag_name_unique', 'UNIQUE(name)', 'The property tag must be unique'),
    ]

    color = fields.Integer("Color")