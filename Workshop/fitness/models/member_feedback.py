from odoo import fields, models


class MemberFeedback(models.Model):
    _name = 'member.feedback'
    _description = 'Member Feedback on Trainer'

    member_id = fields.Many2one('fitness.member', string='Member', required=True, ondelete='cascade')
    trainer_id = fields.Many2one('fitness.trainer', string='Trainer', required=True, ondelete='cascade')
    class_id = fields.Many2one('fitness.class', string='Class')
    rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Fair'),
        ('3', '3 - Good'),
        ('4', '4 - Very Good'),
        ('5', '5 - Excellent'),
    ], string='Rating', required=True)
    feedback_text = fields.Text(string='Feedback')
    feedback_date = fields.Date(string='Date', default=fields.Date.context_today, required=True)

    def name_get(self):
        result = []
        for rec in self:
            name = '%s - %s (%s stars)' % (rec.member_id.name or '', rec.trainer_id.name or '', rec.rating or '?')
            result.append((rec.id, name))
        return result
