# -*- coding: utf-8 -*-
from odoo import fields, models


class HotelRateOverride(models.Model):
    _name = 'hotel.rate.override'
    _description = 'Override Tarif per Tanggal'
    _order = 'date'

    rate_plan_id = fields.Many2one(
        'hotel.rate.plan', string='Rate Plan', required=True, ondelete='cascade')
    date = fields.Date(string='Tanggal', required=True)
    currency_id = fields.Many2one(
        related='rate_plan_id.currency_id', string='Mata Uang', store=True)
    rate = fields.Monetary(string='Tarif', currency_field='currency_id', required=True)
    note = fields.Char(string='Keterangan')

    _sql_constraints = [
        ('date_plan_unique', 'unique(rate_plan_id, date)',
         'Sudah ada override tarif untuk tanggal tersebut pada rate plan ini.'),
    ]
