from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare
import hashlib

class FitnessMember(models.Model):
    _name = "fitness.member"
    _description = "Fitness Member"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Member Name", required=True, tracking=True)
    partner_id = fields.Many2one('res.partner', string='Accounting Contact')
    phone = fields.Char(string='Phone Number', tracking=True)
    email = fields.Char(string='Email', tracking=True)
    membership_type = fields.Selection([
        ('basic', 'Basic'),
        ('premium', 'Premium'),
        ('vip', 'VIP')
    ], default='basic', required=True, tracking=True)

    @api.onchange('membership_type')
    def _onchange_membership_type(self):
        fees = {
            'basic': 1000.0,
            'premium': 2500.0,
            'vip': 3500.0,
        }
        for rec in self:
            rec.monthly_fee = fees.get(rec.membership_type, rec.monthly_fee or 0.0)

    start_date = fields.Date(default=fields.Date.context_today, required=True, tracking=True)
    end_date = fields.Date()
    monthly_fee = fields.Float(default=1000.0, digits='Product Price', required=True)
    package_id = fields.Many2one('membership.package', string='Membership Package', tracking=True)
    state = fields.Selection([
        ('draft', 'Inactive'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled')
    ], default='draft', tracking=True)
    trainer_id = fields.Many2one(
        'fitness.trainer',
        string='Select Your Trainer',
        domain="[('available', '=', True)]",
        tracking=True
    )
    trainer_image = fields.Image(related='trainer_id.image_1920', string='Trainer Photo', readonly=True)
    preferred_class_id = fields.Many2one(
        'fitness.class',
        string='Preferred Class',
        domain="[('trainer_id', '=', trainer_id), ('available_seats', '>', 0)]"
    )
    enrolled_class_ids = fields.Many2many(
        'fitness.class',
        'fitness_member_enrolled_class_rel',
        'member_id',
        'class_id',
        string='Enrolled Classes',
        readonly=True,
    )
    selected_class_ids = fields.Many2many(
        'fitness.class',
        'fitness_member_selected_class_rel',
        'member_id',
        'class_id',
        string='Selected Classes',
    )
    include_classes_in_invoice = fields.Boolean(string='Include selected classes in invoice', default=True)
    amount_due = fields.Float(string='Amount Due', compute='_compute_amount_due', store=True, digits='Product Price')
    instructor_ids = fields.Many2many('fitness.trainer', string='Additional Information')
    feedback_ids = fields.One2many('member.feedback', 'member_id', string='Trainer Feedback')
    additional_notes = fields.Text(string='Additional Information')
    number_of_months = fields.Integer(string='Training Duration (Months)', default=1, required=True)
    duration_days = fields.Integer(compute='_compute_duration_days', store=True)
    active_membership = fields.Boolean(compute='_compute_active_membership', inverse='_inverse_active_membership', store=True)
    member_barcode = fields.Char(string='Member Barcode', readonly=True, copy=False, index=True)

    @api.onchange('trainer_id')
    def _onchange_trainer_id(self):
        for rec in self:
            rec.preferred_class_id = False

    @api.onchange('package_id')
    def _onchange_package_id(self):
        for rec in self:
            if rec.package_id:
                rec.monthly_fee = rec.package_id.price
                rec.number_of_months = rec.package_id.duration_months or 1
                rec.selected_class_ids = [(6, 0, rec.package_id.included_class_ids.ids)]
                rec._update_end_date()

    @api.onchange('start_date', 'number_of_months')
    def _onchange_membership_dates(self):
        for rec in self:
            rec._update_end_date()

    def _update_end_date(self):
        for rec in self:
            if rec.start_date and rec.number_of_months:
                rec.end_date = rec.start_date + relativedelta(months=rec.number_of_months)

    @api.depends('start_date', 'end_date')
    def _compute_duration_days(self):
        for rec in self:
            if rec.start_date and rec.end_date:
                rec.duration_days = (rec.end_date - rec.start_date).days
            else:
                rec.duration_days = 0

    @api.depends('state')
    def _compute_active_membership(self):
        for rec in self:
            rec.active_membership = (rec.state == 'active')

    def _inverse_active_membership(self):
        for rec in self:
            if rec.active_membership:
                if rec.state == 'cancelled':
                    raise ValidationError('Cancelled memberships cannot be activated.')
                rec.state = 'active'
            elif rec.state == 'active':
                rec.state = 'draft'

    def _generate_member_barcode(self):
        """Generate a unique barcode for the member"""
        self.ensure_one()
        # Create a unique barcode using member ID and name
        barcode_data = f"FM-{self.id}-{self.name}".encode()
        barcode_hash = hashlib.md5(barcode_data).hexdigest()[:12].upper()
        return f"FM{self.id:06d}{barcode_hash[:6]}"

    @api.constrains('end_date')
    def _check_dates(self):
        for rec in self:
            if rec.end_date and rec.start_date and rec.end_date < rec.start_date:
                raise ValidationError('End date must be after start date.')

    @api.constrains('monthly_fee')
    def _check_monthly_fee(self):
        for rec in self:
            if float_compare(rec.monthly_fee, 0.0, precision_digits=2) <= 0:
                raise ValidationError('Monthly fee must be positive.')

    def _get_fee_for_membership_type(self, membership_type):
        return {
            'basic': 1000.0,
            'premium': 2500.0,
            'vip': 3500.0,
        }.get(membership_type, 0.0)

    def _prepare_partner_vals(self):
        self.ensure_one()
        vals = {'name': self.name}
        if self.phone:
            vals['phone'] = self.phone
        if self.email:
            vals['email'] = self.email
        return vals

    def _sync_partner_contact(self):
        for rec in self:
            if not (rec.name or rec.phone or rec.email):
                continue
            vals = rec._prepare_partner_vals()
            if rec.partner_id:
                rec.partner_id.write(vals)
            else:
                rec.partner_id = self.env['res.partner'].create(vals)

    def _prepare_member_vals(self, vals):
        """Safely prepare member values by ensuring vals is always a dict."""
        if isinstance(vals, (list, tuple)):
            raise ValueError("_prepare_member_vals expects a dict, not a list/tuple")
        if not isinstance(vals, dict):
            vals = dict(vals)
        
        if vals.get('package_id'):
            package = self.env['membership.package'].browse(vals['package_id'])
            vals.setdefault('monthly_fee', package.price)
            vals.setdefault('number_of_months', package.duration_months or 1)
            vals.setdefault('selected_class_ids', [(6, 0, package.included_class_ids.ids)])
        if 'membership_type' in vals and 'monthly_fee' not in vals:
            vals['monthly_fee'] = self._get_fee_for_membership_type(vals['membership_type'])
        return vals

    @api.model
    def create(self, vals):
        if isinstance(vals, (list, tuple)):
            vals = [self._prepare_member_vals(dict(v)) for v in vals]
            recs = super().create(vals)
            # Apply post-create logic for each record
            for rec in recs:
                if rec.start_date and rec.number_of_months and not rec.end_date:
                    rec.end_date = rec.start_date + relativedelta(months=rec.number_of_months)
                if rec.state == 'active' and not rec.member_barcode:
                    rec.member_barcode = rec._generate_member_barcode()
                rec._sync_partner_contact()
                rec._sync_waitlist_from_selected_classes()
            return recs
        vals = dict(vals)
        vals = self._prepare_member_vals(vals)
        rec = super().create(vals)
        if rec.start_date and rec.number_of_months and not rec.end_date:
            rec.end_date = rec.start_date + relativedelta(months=rec.number_of_months)
        # Generate barcode if member is created as active
        if rec.state == 'active' and not rec.member_barcode:
            rec.member_barcode = rec._generate_member_barcode()
        rec._sync_partner_contact()
        rec._sync_waitlist_from_selected_classes()
        return rec

    def write(self, vals):
        sync_partner = bool({'name', 'phone', 'email', 'partner_id'} & set(vals))
        if vals.get('package_id'):
            package = self.env['membership.package'].browse(vals['package_id'])
            vals.setdefault('monthly_fee', package.price)
            vals.setdefault('number_of_months', package.duration_months or 1)
            vals.setdefault('selected_class_ids', [(6, 0, package.included_class_ids.ids)])
        if 'membership_type' in vals and 'monthly_fee' not in vals:
            vals['monthly_fee'] = self._get_fee_for_membership_type(vals['membership_type'])
        result = super().write(vals)
        if {'start_date', 'number_of_months', 'package_id'} & set(vals):
            for rec in self.filtered(lambda member: member.start_date and member.number_of_months):
                rec.end_date = rec.start_date + relativedelta(months=rec.number_of_months)
        if {'selected_class_ids', 'package_id', 'state'} & set(vals):
            self._sync_waitlist_from_selected_classes()
        if sync_partner:
            self._sync_partner_contact()
        return result

    def activate_membership(self):
        for rec in self:
            if rec.state == 'cancelled':
                raise ValidationError('Cancelled memberships cannot be activated.')
            # Generate barcode if not already generated
            if not rec.member_barcode:
                rec.member_barcode = rec._generate_member_barcode()
            rec.state = 'active'
            # when activating, enroll the member in the selected classes
            if rec.selected_class_ids:
                enrollable_classes = rec.selected_class_ids.filtered(lambda klass: klass.available_seats > 0 or rec.id in klass.attendee_ids.ids)
                rec.enrolled_class_ids = [(6, 0, enrollable_classes.ids)]
                # add this member to each class attendee list so available_seats updates
                for klass in enrollable_classes:
                    if rec.id not in klass.attendee_ids.ids:
                        klass.attendee_ids = [(4, rec.id)]
                rec._sync_waitlist_from_selected_classes()
        return True

    def _sync_waitlist_from_selected_classes(self):
        Waitlist = self.env['class.waitlist']
        for rec in self:
            selected_classes = rec.selected_class_ids
            active_waitlist = Waitlist.search([
                ('member_id', '=', rec.id),
                ('status', '=', 'waiting'),
            ])
            removed_waitlist = active_waitlist.filtered(lambda item: item.class_id not in selected_classes)
            removed_waitlist.write({'status': 'cancelled'})

            for klass in selected_classes:
                if rec.id in klass.attendee_ids.ids:
                    Waitlist.search([
                        ('member_id', '=', rec.id),
                        ('class_id', '=', klass.id),
                        ('status', '=', 'waiting'),
                    ]).write({'status': 'enrolled'})
                    continue
                if klass.available_seats <= 0:
                    existing = Waitlist.search([
                        ('member_id', '=', rec.id),
                        ('class_id', '=', klass.id),
                        ('status', '=', 'waiting'),
                    ], limit=1)
                    if not existing:
                        Waitlist.create({
                            'member_id': rec.id,
                            'class_id': klass.id,
                        })

    @api.depends('monthly_fee', 'number_of_months', 'selected_class_ids.price', 'include_classes_in_invoice')
    def _compute_amount_due(self):
        for rec in self:
            base = (rec.monthly_fee or 0.0) * (rec.number_of_months or 1)
            registration = 25.0
            classes_total = 0.0
            if rec.include_classes_in_invoice:
                for k in rec.selected_class_ids:
                    classes_total += k.price or 0.0
            rec.amount_due = base + registration + classes_total

    def cancel_membership(self):
        for rec in self:
            if rec.state == 'expired':
                raise ValidationError('Expired memberships cannot be cancelled.')
            rec.state = 'cancelled'
        return True

    def expire_membership(self):
        for rec in self:
            rec.state = 'expired'
        return True

    def check_in_class(self, class_id):
        """Check in a member to a class (create attendance record)."""
        self.ensure_one()
        attendance = self.env['fitness.attendance'].create({
            'member_id': self.id,
            'class_id': class_id,
            'present': True,
        })
        return attendance

    @api.model
    def auto_expire_memberships(self):
        """Scheduled action to auto-expire memberships that have reached their end date."""
        today = fields.Date.context_today(self)
        expired_members = self.search([
            ('state', '=', 'active'),
            ('end_date', '<=', today),
        ])
        for member in expired_members:
            member.expire_membership()
        return True
