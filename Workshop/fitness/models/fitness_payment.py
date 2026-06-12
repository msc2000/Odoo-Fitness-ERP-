from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare


class FitnessPayment(models.Model):
    _name = 'fitness.payment'
    _description = 'Fitness Payment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'payment_date desc, id desc'

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True, default='New')
    payment_date = fields.Date(string='Payment Date', default=fields.Date.context_today, required=True, tracking=True)
    due_date = fields.Date(string='Due Date', tracking=True)
    member_id = fields.Many2one('fitness.member', string='Member', tracking=True)
    membership_type = fields.Selection([
        ('basic', 'Basic'),
        ('premium', 'Premium'),
        ('vip', 'VIP'),
    ], string='Membership Type', compute='_compute_member_info', store=True)
    membership_price = fields.Float(string='Membership Fee', compute='_compute_member_info', store=True, digits='Product Price')
    class_id = fields.Many2one('fitness.class', string='Class')
    package_id = fields.Many2one('membership.package', string='Package')
    transaction_type = fields.Selection([
        ('sale', 'Income'),
        ('expense', 'Expense'),
    ], string='Type', default='sale', required=True, tracking=True)
    payment_method = fields.Selection([
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('bank', 'Bank Transfer'),
        ('online', 'Online'),
        ('other', 'Other'),
    ], string='Payment Method', default='cash', required=True)
    amount = fields.Float(string='Amount', required=True, digits='Product Price', tracking=True)
    amount_due = fields.Float(string='Amount Due', digits='Product Price', tracking=True,
        help='Total amount expected from the member. Auto-filled from member record.')
    amount_paid = fields.Float(string='Amount Received', compute='_compute_amount_paid', store=True, digits='Product Price')
    balance = fields.Float(string='Balance Remaining', compute='_compute_balance', store=True, digits='Product Price')
    payment_status = fields.Selection([
        ('due', 'Due'),
        ('partial', 'Partial'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
    ], string='Payment Status', compute='_compute_payment_status', store=True, tracking=True)
    cost_amount = fields.Float(string='Cost', digits='Product Price',
        help='Direct cost such as trainer commission or material cost.')
    profit_loss = fields.Float(string='Profit / Loss', compute='_compute_profit_loss', store=True, digits='Product Price')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('posted', 'Received'),
        ('cancelled', 'Cancelled'),
    ], default='draft', required=True, tracking=True)
    notes = fields.Text()

    @api.depends('state', 'amount')
    def _compute_amount_paid(self):
        for rec in self:
            rec.amount_paid = rec.amount if rec.state == 'posted' else 0.0

    @api.depends('amount_due', 'amount_paid')
    def _compute_balance(self):
        for rec in self:
            rec.balance = (rec.amount_due or 0.0) - (rec.amount_paid or 0.0)

    @api.depends('state', 'amount_due', 'amount_paid', 'due_date')
    def _compute_payment_status(self):
        today = fields.Date.today()
        for rec in self:
            if rec.state == 'cancelled':
                rec.payment_status = 'due'
                continue
            if rec.state == 'posted':
                if (rec.amount_due or 0.0) <= 0 or rec.amount_paid >= rec.amount_due:
                    rec.payment_status = 'paid'
                else:
                    rec.payment_status = 'partial'
            else:
                if rec.due_date and rec.due_date < today:
                    rec.payment_status = 'overdue'
                else:
                    rec.payment_status = 'due'

    @api.depends('transaction_type', 'amount', 'cost_amount', 'state')
    def _compute_profit_loss(self):
        for rec in self:
            if rec.state == 'cancelled':
                rec.profit_loss = 0.0
            elif rec.transaction_type == 'sale':
                rec.profit_loss = (rec.amount or 0.0) - (rec.cost_amount or 0.0)
            else:
                rec.profit_loss = -(rec.amount or 0.0)

    @api.constrains('amount', 'cost_amount')
    def _check_amounts(self):
        for rec in self:
            if float_compare(rec.amount, 0.0, precision_digits=2) <= 0:
                raise ValidationError('Payment amount must be positive.')
            if float_compare(rec.cost_amount, 0.0, precision_digits=2) < 0:
                raise ValidationError('Cost cannot be negative.')

    @api.depends('member_id')
    def _compute_member_info(self):
        for rec in self:
            if rec.member_id:
                rec.membership_type = rec.member_id.membership_type
                rec.membership_price = rec.member_id.monthly_fee or 0.0
            else:
                rec.membership_type = False
                rec.membership_price = 0.0

    @api.onchange('member_id')
    def _onchange_member_id(self):
        for rec in self:
            if rec.member_id:
                rec.amount_due = rec.member_id.amount_due or 0.0
                rec.amount = rec.member_id.monthly_fee or rec.amount_due

    @api.onchange('class_id')
    def _onchange_class_id(self):
        for rec in self:
            if rec.class_id:
                rec.amount = (rec.amount or 0.0) + (rec.class_id.price or 0.0)
                rec.amount_due = (rec.amount_due or 0.0) + (rec.class_id.price or 0.0)

    @api.onchange('package_id')
    def _onchange_package_id(self):
        for rec in self:
            if rec.package_id:
                rec.amount = rec.package_id.price or rec.amount

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('fitness.payment') or 'New'
        return super().create(vals_list)

    def action_post(self):
        self.write({'state': 'posted'})
        return True

    def action_cancel(self):
        self.write({'state': 'cancelled'})
        return True

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
        return True
