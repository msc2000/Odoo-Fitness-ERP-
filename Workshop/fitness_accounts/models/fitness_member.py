from odoo import fields, models
from odoo.exceptions import UserError

class FitnessMember(models.Model):
    _inherit = 'fitness.member'

    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True)

    def activate_membership(self):
        result = super().activate_membership()
        for rec in self:
            if rec.invoice_id or not rec.partner_id:
                continue
            invoice_lines = [
                fields.Command.create({
                    'name': 'Membership fee',
                    'quantity': rec.number_of_months or 1,
                    'price_unit': rec.monthly_fee,
                }),
                fields.Command.create({
                    'name': 'Registration fee',
                    'quantity': 1,
                    'price_unit': 25.0,
                }),
            ]
            # add selected classes as separate invoice lines if requested
            if getattr(rec, 'include_classes_in_invoice', True):
                for klass in rec.selected_class_ids:
                    invoice_lines.append(fields.Command.create({
                        'name': 'Class: %s' % (klass.name or ''),
                        'quantity': 1,
                        'price_unit': klass.price if hasattr(klass, 'price') else 0.0,
                    }))

            invoice = self.env['account.move'].create({
                'partner_id': rec.partner_id.id,
                'move_type': 'out_invoice',
                'invoice_line_ids': invoice_lines,
            })
            rec.invoice_id = invoice.id
        return result

    def view_invoice(self):
        self.ensure_one()
        return self.invoice_id.get_formview_action()

    def create_invoice(self):
        for rec in self:
            if rec.invoice_id:
                continue
            if not rec.partner_id:
                raise UserError('Please set a Contact on the member before creating an invoice.')
            invoice_lines = [
                fields.Command.create({
                    'name': 'Membership fee',
                    'quantity': rec.number_of_months or 1,
                    'price_unit': rec.monthly_fee,
                }),
                fields.Command.create({
                    'name': 'Registration fee',
                    'quantity': 1,
                    'price_unit': 25.0,
                }),
            ]
            if getattr(rec, 'include_classes_in_invoice', True):
                for klass in rec.selected_class_ids:
                    invoice_lines.append(fields.Command.create({
                        'name': 'Class: %s' % (klass.name or ''),
                        'quantity': 1,
                        'price_unit': klass.price if hasattr(klass, 'price') else 0.0,
                    }))
            invoice = self.env['account.move'].create({
                'partner_id': rec.partner_id.id,
                'move_type': 'out_invoice',
                'invoice_line_ids': invoice_lines,
            })
            rec.invoice_id = invoice.id
        # if single record, open its invoice form
        if len(self) == 1 and self.invoice_id:
            return self.invoice_id.get_formview_action()
        return True

    def register_payment(self):
        for rec in self:
            if not rec.invoice_id:
                continue
            invoice = rec.invoice_id
            # find a journal to use for payment
            journal = self.env['account.journal'].search([('type', 'in', ('bank', 'cash'))], limit=1)
            if not journal:
                raise ValueError('No suitable payment journal found.')
            amount = invoice.amount_residual if invoice.amount_residual else invoice.amount_total
            payment_vals = {
                'partner_id': invoice.partner_id.id,
                'partner_type': 'customer',
                'payment_type': 'inbound',
                'amount': amount,
                'journal_id': journal.id,
                'payment_method_id': self.env.ref('account.account_payment_method_manual_in').id if self.env.ref('account.account_payment_method_manual_in', False) else False,
            }
            payment = self.env['account.payment'].create({k: v for k, v in payment_vals.items() if v})
            # post the payment
            if hasattr(payment, 'action_post'):
                payment.action_post()
            elif hasattr(payment, 'post'):
                payment.post()
            # reconcile with invoice if possible
            try:
                invoice.js_assign_outstanding_line(payment.move_id.line_ids.filtered(lambda l: l.account_id.user_type_id.type in ('receivable')))
            except Exception:
                pass
        return True
