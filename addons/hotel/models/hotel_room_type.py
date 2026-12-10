# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


def default_idr(env):
    """Mata uang bawaan: Rupiah (fallback ke mata uang perusahaan)."""
    return env.ref('base.IDR', raise_if_not_found=False) or env.company.currency_id


class HotelRoomType(models.Model):
    _name = 'hotel.room.type'
    _description = 'Tipe Kamar'
    _order = 'name'

    name = fields.Char(string='Nama Tipe Kamar', required=True)
    code = fields.Char(string='Kode', required=True)
    base_occupancy = fields.Integer(string='Kapasitas Dasar', default=2, required=True)
    max_occupancy = fields.Integer(string='Kapasitas Maksimal', default=2, required=True)
    currency_id = fields.Many2one(
        'res.currency', string='Mata Uang', required=True,
        default=lambda self: default_idr(self.env))
    base_rate = fields.Monetary(string='Tarif Dasar per Malam', currency_field='currency_id')
    extra_adult_charge = fields.Monetary(
        string='Biaya Tambahan Dewasa', currency_field='currency_id',
        help='Per dewasa di atas kapasitas dasar, per malam.')
    extra_child_charge = fields.Monetary(
        string='Biaya Tambahan Anak', currency_field='currency_id',
        help='Per anak di atas kapasitas dasar, per malam.')
    room_ids = fields.One2many('hotel.room', 'room_type_id', string='Kamar Fisik')
    rate_plan_ids = fields.One2many('hotel.rate.plan', 'room_type_id', string='Rate Plan')

    def _lock_for_booking(self):
        """Kunci baris tipe kamar sebelum menghitung stok (aturan 14).

        ID diurutkan agar dua transaksi mengunci dengan urutan yang sama.
        """
        if not self.ids:
            return
        self.env.flush_all()
        self.env.cr.execute(
            'SELECT id FROM hotel_room_type WHERE id IN %s FOR UPDATE',
            (tuple(sorted(self.ids)),))

    @api.constrains('base_occupancy', 'max_occupancy')
    def _check_occupancy(self):
        for rec in self:
            if rec.base_occupancy < 1:
                raise ValidationError('Kapasitas dasar minimal 1 orang.')
            if rec.max_occupancy < rec.base_occupancy:
                raise ValidationError(
                    'Kapasitas maksimal tidak boleh lebih kecil dari kapasitas dasar.')
