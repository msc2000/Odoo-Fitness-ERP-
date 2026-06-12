from odoo import api, models, fields
from odoo.exceptions import UserError

class EstatePropertyOffer(models.Model):
    _name = "estate.property.offer"
    _description = "Property offers"

    price = fields.Float(required=True)
    buyer_id = fields.Many2one("res.partner", required=True)
    property_id = fields.Many2one("estate.property", required=True)
    state = fields.Selection(selection=[("accepted", "Accepted"), ("refused", "Refused")])

    _sql_constraints = [
        ('estate_property_offer_price_positive', 'CHECK(price > 0)', 'The offer price must be strictly positive'),
    ]

    property_type_id = fields.Many2one("estate.property.type", related="property_id.property_type_id")

    def accept_offer(self):
        for record in self:
            if record.property_id.state == "offer_accepted":
                raise UserError("There is already an accepted offer on this property")
            elif record.state == "refused":
                raise UserError("refused offers cannot be accepted")
            else:
                record.state = "accepted"
                record.property_id.selling_price = record.price
                record.property_id.state = "offer_accepted"
                record.property_id.buyer_id = record.buyer_id.id

    def refuse_offer(self):
        for record in self:
            if record.state == "accepted":
                raise UserError("Accepted offers cannot be refused")
            else:
                record.state = "refused"

