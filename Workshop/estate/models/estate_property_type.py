from odoo import api, models, fields

class EstatePropertyType(models.Model):
    _name = "estate.property.type"
    _description = "Estate Property Types"

    name = fields.Char(required=True)

    _sql_constraints = [
        ('estate_property_type_name_unique', 'UNIQUE(name)', 'The property type must be unique'),
    ]

    property_ids = fields.One2many("estate.property", "property_type_id")

    offer_ids = fields.One2many("estate.property.offer", "property_type_id")

    offer_count = fields.Integer(compute="_compute_offer_count")

    @api.depends("offer_ids")
    def _compute_offer_count(self):
        for record in self:
            record.offer_count = len(record.offer_ids)
