# -*- coding: utf-8 -*-
from datetime import date

from odoo.tests import tagged

from .common import HotelCommon


@tagged('post_install', '-at_install')
class TestReservationRates(HotelCommon):

    def test_fri_sun_two_adults(self):
        """Skenario 1: Jum 15 Jan - Min 17 Jan 2027, 2 malam @977.500."""
        rsv = self._make_reservation(date(2027, 1, 15), date(2027, 1, 17))
        self.assertEqual(rsv.nights, 2)
        self.assertEqual(rsv.night_ids.mapped('date'), [date(2027, 1, 15), date(2027, 1, 16)])
        self.assertEqual(rsv.night_ids.mapped('room_rate'), [977500, 977500])
        self.assertEqual(rsv.total_amount, 1955000)

    def test_thu_mon_three_adults_extra_charge(self):
        """Skenario 2: Kam 14 - Sen 18 Jan 2027, 3 dewasa."""
        rsv = self._make_reservation(date(2027, 1, 14), date(2027, 1, 18), adults=3)
        self.assertEqual(
            rsv.night_ids.mapped('subtotal'), [1050000, 1177500, 1177500, 1050000])
        self.assertEqual(rsv.total_extra_charge, 800000)
        self.assertEqual(rsv.total_amount, 4455000)

    def test_override_beats_season(self):
        """Skenario 3: override 31 Des menang atas Natal; Natal prioritas 10 menang atas Akhir Pekan."""
        rsv = self._make_reservation(date(2026, 12, 31), date(2027, 1, 2))
        self.assertEqual(rsv.night_ids.mapped('room_rate'), [1700000, 1190000])
        self.assertEqual(rsv.total_amount, 2890000)

    def test_base_rate_when_no_season_or_override(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        self.assertEqual(rsv.total_amount, 850000)

    def test_fixed_season_rate(self):
        self.env['hotel.rate.season'].create({
            'name': 'Tetap', 'rate_plan_id': self.plan_dlx.id,
            'date_start': date(2027, 3, 1), 'date_end': date(2027, 3, 31),
            'adjustment_type': 'fixed', 'fixed_rate': 1000000, 'priority': 5,
        })
        rsv = self._make_reservation(date(2027, 3, 2), date(2027, 3, 3))
        self.assertEqual(rsv.total_amount, 1000000)

    def test_inactive_season_ignored(self):
        self.season_weekend.active = False
        rsv = self._make_reservation(date(2027, 1, 15), date(2027, 1, 17))
        self.assertEqual(rsv.total_amount, 1700000)

    def test_extra_children_use_remaining_base_quota(self):
        """1 dewasa + 2 anak di kapasitas dasar 2: kuota sisa 1, jadi 1 anak ekstra."""
        rsv = self._make_reservation(
            date(2027, 1, 13), date(2027, 1, 14), adults=1, children=2)
        self.assertEqual(rsv.total_extra_charge, 100000)

    def test_extra_adult_and_child(self):
        """2 dewasa + 2 anak (Deluxe, dasar 2): 2 anak ekstra."""
        rsv = self._make_reservation(
            date(2027, 1, 13), date(2027, 1, 14), adults=2, children=2)
        self.assertEqual(rsv.total_extra_charge, 200000)

    def test_season_change_does_not_alter_existing_nights(self):
        """Skenario 9 / aturan 6."""
        rsv = self._make_reservation(date(2027, 1, 15), date(2027, 1, 17))
        self.season_weekend.value = 50
        self.plan_dlx.base_rate = 1000000
        self.assertEqual(rsv.night_ids.mapped('room_rate'), [977500, 977500])
        self.assertEqual(rsv.total_amount, 1955000)

    def test_nights_recomputed_when_trigger_field_changes(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        rsv.write({'check_out': date(2027, 1, 15)})
        self.assertEqual(len(rsv.night_ids), 2)
        rsv.adults = 3
        self.assertEqual(rsv.total_extra_charge, 400000)

    def test_nights_not_recomputed_on_unrelated_change(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        night_ids = rsv.night_ids.ids
        rsv.room_id = self.room_301
        self.assertEqual(rsv.night_ids.ids, night_ids)

    def test_noop_write_does_not_overwrite_stored_rates(self):
        """Regression bug fix: write dengan nilai trigger sama tidak boleh menghitung ulang tarif lama."""
        rsv = self._make_reservation(date(2027, 1, 15), date(2027, 1, 17))
        night_ids = rsv.night_ids.ids
        self.season_weekend.value = 50
        rsv.write({'adults': rsv.adults, 'check_in': rsv.check_in})
        self.assertEqual(rsv.night_ids.ids, night_ids)
        self.assertEqual(rsv.night_ids.mapped('room_rate'), [977500, 977500])
        self.assertEqual(rsv.total_amount, 1955000)
