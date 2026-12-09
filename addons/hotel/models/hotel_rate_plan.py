# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .hotel_room_type import default_idr

# Urutan sesuai date.weekday(): Senin = 0 ... Minggu = 6
WEEKDAY_FIELDS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')


class HotelRatePlan(models.Model):
    _name = 'hotel.rate.plan'
    _description = 'Rate Plan'
    _order = 'room_type_id, id'

    name = fields.Char(string='Nama Rate Plan', required=True)
    code = fields.Char(string='Kode', required=True)
    room_type_id = fields.Many2one(
        'hotel.room.type', string='Tipe Kamar', required=True, ondelete='cascade')
    meal_plan = fields.Selection([
        ('room_only', 'Room Only'),
        ('breakfast', 'Termasuk Sarapan'),
        ('half_board', 'Half Board'),
        ('full_board', 'Full Board'),
    ], string='Paket Makan', default='room_only', required=True)
    currency_id = fields.Many2one(
        'res.currency', string='Mata Uang', required=True,
        default=lambda self: default_idr(self.env))
    base_rate = fields.Monetary(string='Tarif Dasar per Malam', currency_field='currency_id')
    is_default = fields.Boolean(string='Rate Plan Default')
    season_ids = fields.One2many('hotel.rate.season', 'rate_plan_id', string='Tarif Musiman')
    override_ids = fields.One2many('hotel.rate.override', 'rate_plan_id', string='Override Tarif')

    @api.constrains('base_rate')
    def _check_base_rate(self):
        for rec in self:
            if rec.base_rate < 0:
                raise ValidationError('Tarif dasar rate plan tidak boleh negatif.')

    @api.constrains('is_default', 'room_type_id')
    def _check_single_default(self):
        for rec in self.filtered('is_default'):
            other = self.search([
                ('room_type_id', '=', rec.room_type_id.id),
                ('is_default', '=', True),
                ('id', '!=', rec.id),
            ], limit=1)
            if other:
                raise ValidationError(
                    'Tipe kamar %s sudah memiliki rate plan default (%s).'
                    % (rec.room_type_id.name, other.name))

    def get_rate_for_date(self, day):
        """Tarif kamar satu malam: override > musim prioritas tertinggi > tarif dasar."""
        self.ensure_one()
        override = self.override_ids.filtered(lambda o: o.date == day)[:1]
        if override:
            return override.rate
        weekday_field = WEEKDAY_FIELDS[day.weekday()]
        seasons = self.season_ids.filtered(
            lambda s: s.active and s.date_start <= day <= s.date_end and s[weekday_field])
        if seasons:
            season = seasons.sorted(key=lambda s: (s.priority, s.id), reverse=True)[0]
            return season.get_rate(self.base_rate)
        return self.base_rate
