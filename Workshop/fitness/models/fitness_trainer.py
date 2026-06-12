from odoo import api, fields, models

class FitnessTrainer(models.Model):
    _name = 'fitness.trainer'
    _description = 'Fitness Trainer'

    name = fields.Char(required=True)
    image_1920 = fields.Image(string='Photo')
    specialization = fields.Char()
    available = fields.Boolean(default=True)
    fitness_class_ids = fields.One2many('fitness.class', 'trainer_id', string='Classes')
    class_count = fields.Integer(compute='_compute_class_count')
    total_revenue = fields.Float(compute='_compute_total_revenue', string='Total Revenue')
    student_count = fields.Integer(compute='_compute_student_count', string='Total Students')

    @api.depends('fitness_class_ids')
    def _compute_class_count(self):
        for rec in self:
            rec.class_count = len(rec.fitness_class_ids)

    @api.depends('fitness_class_ids.attendee_ids')
    def _compute_student_count(self):
        """Count unique students across all trainer's classes."""
        for rec in self:
            students = set()
            for klass in rec.fitness_class_ids:
                students.update(klass.attendee_ids.ids)
            rec.student_count = len(students)

    def _compute_total_revenue(self):
        """Compute posted sales for members/classes connected to this trainer."""
        for rec in self:
            payments = self.env['fitness.payment'].search([
                ('transaction_type', '=', 'sale'),
                ('state', '=', 'posted'),
                '|',
                ('member_id.trainer_id', '=', rec.id),
                ('class_id.trainer_id', '=', rec.id),
            ])
            rec.total_revenue = sum(payments.mapped('amount'))
