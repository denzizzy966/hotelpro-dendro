# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError


class HotelReservationNight(models.Model):
    _name = 'hotel.reservation.night'
    _description = 'Baris Malam Reservasi'
    _order = 'reservation_id, date'

    reservation_id = fields.Many2one(
        'hotel.reservation', string='Reservasi', required=True, ondelete='cascade', index=True)
    date = fields.Date(string='Tanggal Malam', required=True)
    currency_id = fields.Many2one(
        related='reservation_id.currency_id', string='Mata Uang', store=True)
    room_rate = fields.Monetary(string='Tarif Kamar', currency_field='currency_id')
    extra_charge = fields.Monetary(string='Biaya Tamu Tambahan', currency_field='currency_id')
    subtotal = fields.Monetary(
        string='Subtotal', currency_field='currency_id', compute='_compute_subtotal', store=True)
    is_billed = fields.Boolean(string='Sudah Ditagihkan', default=False)

    @api.depends('room_rate', 'extra_charge')
    def _compute_subtotal(self):
        for rec in self:
            rec.subtotal = rec.room_rate + rec.extra_charge

    def unlink(self):
        if self.filtered('is_billed'):
            raise UserError('Malam yang sudah ditagihkan tidak boleh dihapus.')
        return super().unlink()
