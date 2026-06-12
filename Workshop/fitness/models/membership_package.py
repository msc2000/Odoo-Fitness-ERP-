from odoo import api, fields, models


class MembershipPackage(models.Model):
    _name = 'membership.package'
    _description = 'Membership Package'

    name = fields.Selection([
        ('basic', 'Basic'),
        ('premium', 'Premium'),
        ('vip', 'VIP'),
    ], string='Package Name', required=True, default='basic')
    description = fields.Text(string='Description')
    duration_months = fields.Integer(string='Duration (Months)', default=1)
    price = fields.Float(string='Price', digits='Product Price')
    class_limit = fields.Integer(string='Classes Included', default=0, help='0 = unlimited')
    active = fields.Boolean(string='Active', default=True)
    included_class_ids = fields.Many2many(
        'fitness.class',
        'membership_package_class_rel',
        'package_id',
        'class_id',
        string='Included Classes'
    )
    member_ids = fields.One2many('fitness.member', 'package_id', string='Members')
    member_count = fields.Integer(string='Total Members', compute='_compute_member_stats', store=True)
    active_member_count = fields.Integer(string='Active', compute='_compute_member_stats', store=True)
    draft_member_count = fields.Integer(string='Inactive', compute='_compute_member_stats', store=True)
    expired_member_count = fields.Integer(string='Expired', compute='_compute_member_stats', store=True)
    cancelled_member_count = fields.Integer(string='Cancelled', compute='_compute_member_stats', store=True)
    total_revenue = fields.Float(string='Total Revenue', compute='_compute_member_stats', store=True, digits='Product Price')

    @api.depends('member_ids.state', 'member_ids.amount_due')
    def _compute_member_stats(self):
        for rec in self:
            members = rec.member_ids
            rec.member_count = len(members)
            rec.active_member_count = len(members.filtered(lambda m: m.state == 'active'))
            rec.draft_member_count = len(members.filtered(lambda m: m.state == 'draft'))
            rec.expired_member_count = len(members.filtered(lambda m: m.state == 'expired'))
            rec.cancelled_member_count = len(members.filtered(lambda m: m.state == 'cancelled'))
            rec.total_revenue = sum(members.filtered(lambda m: m.state == 'active').mapped('amount_due'))

    def action_view_members(self):
        self.ensure_one()
        return self._member_action([])

    def action_view_active_members(self):
        self.ensure_one()
        return self._member_action([('state', '=', 'active')])

    def action_view_draft_members(self):
        self.ensure_one()
        return self._member_action([('state', '=', 'draft')])

    def action_view_expired_members(self):
        self.ensure_one()
        return self._member_action([('state', '=', 'expired')])

    def action_view_cancelled_members(self):
        self.ensure_one()
        return self._member_action([('state', '=', 'cancelled')])

    def _member_action(self, extra_domain):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Members',
            'res_model': 'fitness.member',
            'view_mode': 'list,form',
            'domain': [('package_id', '=', self.id)] + extra_domain,
        }

    def name_get(self):
        result = []
        for rec in self:
            package_name = dict(rec._fields['name'].selection).get(rec.name, rec.name or '')
            name = '%s (%s mo - %s)' % (package_name, rec.duration_months or '', rec.price or '')
            result.append((rec.id, name))
        return result
