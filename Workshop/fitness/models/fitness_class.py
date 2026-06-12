import os
import sys
try:
    from odoo import api, fields, models
except ModuleNotFoundError:
    # Allow local syntax testing with a stub Odoo package placed in Workshop/odoo_stub/odoo
    stub_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'odoo_stub'))
    if os.path.isdir(stub_path):
        sys.path.insert(0, stub_path)
        from odoo import api, fields, models
    else:
        sys.stderr.write(
            "This file is an Odoo addon model and must be executed inside an Odoo server environment.\n"
        )
        sys.stderr.write(
            "Do not run this file directly. Start Odoo and open the module through the Odoo UI or CLI.\n"
        )
        sys.exit(1)


class FitnessClass(models.Model):
    _name = 'fitness.class'
    _description = 'Fitness Class'

    name = fields.Char(required=True)
    trainer_id = fields.Many2one('fitness.trainer', string='Trainer')
    room = fields.Char()
    schedule_date = fields.Datetime(string='Start Time')
    duration = fields.Float(string='Duration (Hours)')
    capacity = fields.Integer(default=10)
    price = fields.Float(string='Price', digits='Product Price', default=0.0)
    attendee_ids = fields.Many2many('fitness.member', string='Attendees')
    available_seats = fields.Integer(compute='_compute_available_seats', store=True)

    @api.depends('capacity', 'attendee_ids')
    def _compute_available_seats(self):
        for rec in self:
            rec.available_seats = max(rec.capacity - len(rec.attendee_ids), 0)

    def name_get(self):
        result = []
        for rec in self:
            name = rec.name or ''
            if rec.schedule_date:
                name += ' (%s)' % fields.Datetime.to_string(rec.schedule_date)
            if rec.duration:
                name += ' - %sh' % rec.duration
            result.append((rec.id, name))
        return result
