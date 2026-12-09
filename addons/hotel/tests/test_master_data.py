# -*- coding: utf-8 -*-
from datetime import date

from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HotelCommon


@tagged('post_install', '-at_install')
class TestMasterData(HotelCommon):

    def test_room_type_max_below_base_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hotel.room.type'].create({
                'name': 'Salah', 'code': 'X', 'base_occupancy': 3, 'max_occupancy': 2,
            })

    def test_room_type_base_occupancy_minimum_one(self):
        with self.assertRaises(ValidationError):
            self.env['hotel.room.type'].create({
                'name': 'Salah', 'code': 'X', 'base_occupancy': 0, 'max_occupancy': 2,
            })

    def test_season_end_before_start_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hotel.rate.season'].create({
                'name': 'Terbalik', 'rate_plan_id': self.plan_dlx.id,
                'date_start': date(2027, 2, 10), 'date_end': date(2027, 2, 1),
            })

    def test_override_unique_per_plan_and_date(self):
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            self.env['hotel.rate.override'].create({
                'rate_plan_id': self.plan_dlx.id, 'date': date(2026, 12, 31), 'rate': 1,
            })

    def test_security_admin_in_manager_group(self):
        manager = self.env.ref('hotel.group_hotel_manager')
        all_users = manager.with_context(active_test=False).users
        self.assertIn(self.env.ref('base.user_admin'), all_users)
        self.assertIn(self.env.ref('base.user_root'), all_users)
        self.assertIn(self.env.ref('hotel.group_hotel_receptionist'), manager.implied_ids)
        self.assertIn(self.env.ref('hotel.group_hotel_housekeeping'), manager.implied_ids)

    def test_rate_plan_negative_base_rate_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hotel.rate.plan'].create({
                'name': 'Negatif', 'code': 'NEG',
                'room_type_id': self.type_sup.id, 'base_rate': -100000,
            })

    def test_rate_plan_single_default_per_room_type(self):
        with self.assertRaises(ValidationError):
            self.env['hotel.rate.plan'].create({
                'name': 'Default Kedua', 'code': 'DEF2',
                'room_type_id': self.type_dlx.id, 'base_rate': 900000,
                'is_default': True,
            })
