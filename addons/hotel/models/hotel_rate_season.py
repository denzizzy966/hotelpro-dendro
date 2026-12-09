# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HotelRateSeason(models.Model):
    _name = 'hotel.rate.season'
    _description = 'Tarif Musiman'
    _order = 'priority desc, id'

    name = fields.Char(string='Nama Musim', required=True)
    rate_plan_id = fields.Many2one(
        'hotel.rate.plan', string='Rate Plan', required=True, ondelete='cascade')
    currency_id = fields.Many2one(
        related='rate_plan_id.currency_id', string='Mata Uang', store=True)
    date_start = fields.Date(string='Tanggal Mulai', required=True)
    date_end = fields.Date(string='Tanggal Selesai', required=True)
    mon = fields.Boolean(string='Sen', default=True)
    tue = fields.Boolean(string='Sel', default=True)
    wed = fields.Boolean(string='Rab', default=True)
    thu = fields.Boolean(string='Kam', default=True)
    fri = fields.Boolean(string='Jum', default=True)
    sat = fields.Boolean(string='Sab', default=True)
    sun = fields.Boolean(string='Min', default=True)
    adjustment_type = fields.Selection([
        ('percentage', 'Persentase dari Dasar'),
        ('fixed', 'Tarif Tetap'),
    ], string='Jenis Penyesuaian', default='percentage', required=True)
    value = fields.Float(
        string='Persentase (%)',
        help='Dipakai jika jenis penyesuaian Persentase. Contoh 15 = +15%, -10 = diskon 10%.')
    fixed_rate = fields.Monetary(
        string='Tarif Tetap', currency_field='currency_id',
        help='Dipakai jika jenis penyesuaian Tarif Tetap.')
    priority = fields.Integer(
        string='Prioritas', default=0,
        help='Semakin besar angkanya, semakin tinggi prioritasnya.')
    active = fields.Boolean(string='Aktif', default=True)

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            if rec.date_end < rec.date_start:
                raise ValidationError(
                    'Tanggal selesai musim "%s" tidak boleh sebelum tanggal mulai.' % rec.name)

    def get_rate(self, base_rate):
        """Tarif satu malam menurut musim ini, dihitung dari tarif dasar rate plan."""
        self.ensure_one()
        if self.adjustment_type == 'fixed':
            return self.fixed_rate
        return self.currency_id.round(base_rate * (1 + self.value / 100.0))
