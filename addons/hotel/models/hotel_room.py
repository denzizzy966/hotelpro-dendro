# -*- coding: utf-8 -*-
from odoo import fields, models


class HotelRoom(models.Model):
    _name = 'hotel.room'
    _description = 'Kamar Fisik'
    _order = 'name'

    name = fields.Char(string='Nomor Kamar', required=True)
    floor = fields.Char(string='Lantai')
    room_type_id = fields.Many2one(
        'hotel.room.type', string='Tipe Kamar', required=True, ondelete='restrict')
    status = fields.Selection([
        ('available', 'Tersedia'),
        ('occupied', 'Terisi'),
        ('maintenance', 'Perbaikan'),
        ('blocked', 'Diblokir'),
    ], string='Status Kamar', default='available', required=True)
    housekeeping_status = fields.Selection([
        ('clean', 'Bersih'),
        ('dirty', 'Kotor'),
        ('cleaning', 'Sedang Dibersihkan'),
        ('inspecting', 'Inspeksi'),
        ('out_of_order', 'Rusak'),
    ], string='Status Housekeeping', default='clean', required=True)
