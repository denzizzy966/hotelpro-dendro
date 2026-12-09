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
        self.assertIn(self.env.ref('base.user_admin'), manager.users)
        self.assertIn(self.env.ref('base.user_root'), manager.users)
        self.assertIn(self.env.ref('hotel.group_hotel_receptionist'), manager.implied_ids)
        self.assertIn(self.env.ref('hotel.group_hotel_housekeeping'), manager.implied_ids)
