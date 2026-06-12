from odoo import fields, models


class PaymentWizard(models.TransientModel):
    _name = 'payment.wizard'
    _description = 'Payment Registration Wizard'

    member_id = fields.Many2one('fitness.member', string='Member', required=True)
    invoice_id = fields.Many2one('account.move', string='Invoice', related='member_id.invoice_id', readonly=True)
    amount = fields.Float(string='Amount', digits='Account', required=True)
    payment_method_id = fields.Many2one('account.payment.method', string='Payment Method', required=True)
    journal_id = fields.Many2one('account.journal', string='Journal', domain="[('type', 'in', ('bank', 'cash'))]", required=True)
    memo = fields.Char(string='Memo')

    def action_register_payment(self):
        """Create and post account.payment, then reconcile with invoice."""
        self.ensure_one()
        if not self.invoice_id:
            return {'type': 'ir.actions.act_window_close'}
        
        payment = self.env['account.payment'].create({
            'partner_id': self.invoice_id.partner_id.id,
            'partner_type': 'customer',
            'payment_type': 'inbound',
            'amount': self.amount,
            'journal_id': self.journal_id.id,
            'payment_method_id': self.payment_method_id.id,
            'ref': self.memo or '',
        })
        
        # post the payment
        if hasattr(payment, 'action_post'):
            payment.action_post()
        elif hasattr(payment, 'post'):
            payment.post()
        
        # try to reconcile with invoice
        try:
            if hasattr(self.invoice_id, 'js_assign_outstanding_line'):
                self.invoice_id.js_assign_outstanding_line(
                    payment.move_id.line_ids.filtered(
                        lambda l: l.account_id.user_type_id.type in ('asset_receivable',)
                    )
                )
        except Exception:
            pass
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'res_id': payment.id,
            'view_mode': 'form',
        }
