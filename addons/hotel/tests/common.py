# -*- coding: utf-8 -*-
from datetime import date

from odoo.tests.common import TransactionCase


class HotelCommon(TransactionCase):
    """Data uji mandiri (tidak bergantung pada data demo)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.idr = cls.env.ref('base.IDR')
        RoomType = cls.env['hotel.room.type']
        Room = cls.env['hotel.room']
        Plan = cls.env['hotel.rate.plan']

        cls.type_sup = RoomType.create({
            'name': 'Superior Double Uji', 'code': 'SUPT', 'base_occupancy': 2,
            'max_occupancy': 3, 'currency_id': cls.idr.id, 'base_rate': 600000,
            'extra_adult_charge': 150000, 'extra_child_charge': 75000,
        })
        cls.type_dlx = RoomType.create({
            'name': 'Deluxe King Uji', 'code': 'DLXT', 'base_occupancy': 2,
            'max_occupancy': 4, 'currency_id': cls.idr.id, 'base_rate': 850000,
            'extra_adult_charge': 200000, 'extra_child_charge': 100000,
        })
        cls.room_201 = Room.create({'name': 'T201', 'room_type_id': cls.type_sup.id})
        cls.room_301 = Room.create({'name': 'T301', 'room_type_id': cls.type_dlx.id})

        cls.plan_sup = Plan.create({
            'name': 'BAR', 'code': 'BAR', 'room_type_id': cls.type_sup.id,
            'currency_id': cls.idr.id, 'base_rate': 600000, 'is_default': True,
        })
        cls.plan_dlx = Plan.create({
            'name': 'BAR', 'code': 'BAR', 'room_type_id': cls.type_dlx.id,
            'currency_id': cls.idr.id, 'base_rate': 850000, 'is_default': True,
        })
        Season = cls.env['hotel.rate.season']
        cls.season_weekend = Season.create({
            'name': 'Akhir Pekan', 'rate_plan_id': cls.plan_dlx.id,
            'date_start': date(2026, 1, 1), 'date_end': date(2030, 12, 31),
            'mon': False, 'tue': False, 'wed': False, 'thu': False, 'sun': False,
            'adjustment_type': 'percentage', 'value': 15, 'priority': 0,
        })
        cls.season_nataru = Season.create({
            'name': 'Natal & Tahun Baru', 'rate_plan_id': cls.plan_dlx.id,
            'date_start': date(2026, 12, 20), 'date_end': date(2027, 1, 3),
            'adjustment_type': 'percentage', 'value': 40, 'priority': 10,
        })
        cls.env['hotel.rate.override'].create({
            'rate_plan_id': cls.plan_dlx.id, 'date': date(2026, 12, 31),
            'rate': 1700000, 'note': 'Malam Tahun Baru',
        })
        cls.guest = cls.env['res.partner'].create({'name': 'Tamu Uji'})

    def _reservation_vals(self, check_in, check_out, **kwargs):
        vals = {
            'partner_id': self.guest.id,
            'room_type_id': self.type_dlx.id,
            'check_in': check_in,
            'check_out': check_out,
            'adults': 2,
            'children': 0,
        }
        vals.update(kwargs)
        return vals

    def _make_reservation(self, check_in, check_out, **kwargs):
        return self.env['hotel.reservation'].create(
            self._reservation_vals(check_in, check_out, **kwargs))
