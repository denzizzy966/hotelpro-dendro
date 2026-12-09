# -*- coding: utf-8 -*-
from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from .common import HotelCommon


@tagged('post_install', '-at_install')
class TestReservationRules(HotelCommon):

    # --- Aturan 1: tanggal ---------------------------------------------
    def test_checkout_equal_checkin_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(date(2027, 1, 13), date(2027, 1, 13))

    def test_checkout_before_checkin_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(date(2027, 1, 13), date(2027, 1, 12))

    def test_checkout_date_not_counted_as_night(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        self.assertEqual(rsv.nights, 1)
        self.assertEqual(len(rsv.night_ids), 1)

    # --- Aturan 4: kapasitas -------------------------------------------
    def test_over_max_occupancy_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(date(2027, 1, 13), date(2027, 1, 14), adults=5)

    def test_adults_minimum_one(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(date(2027, 1, 13), date(2027, 1, 14), adults=0)

    def test_negative_children_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(date(2027, 1, 13), date(2027, 1, 14), children=-1)

    # --- Aturan 5: kamar fisik & rate plan -------------------------------
    def test_room_of_other_type_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(
                date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_201.id)

    def test_maintenance_and_blocked_room_rejected(self):
        for status in ('maintenance', 'blocked'):
            self.room_301.status = status
            with self.assertRaises(ValidationError):
                self._make_reservation(
                    date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_301.id)

    def test_rate_plan_of_other_type_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(
                date(2027, 1, 13), date(2027, 1, 14), rate_plan_id=self.plan_sup.id)

    def test_default_rate_plan_filled(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        self.assertEqual(rsv.rate_plan_id, self.plan_dlx)

    # --- Penomoran ----------------------------------------------------------
    def test_sequence_format(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        self.assertRegex(rsv.name, r'^RSV-\d{6}-\d{4}$')

    # --- Aturan 7: malam yang ditagihkan ------------------------------------
    def test_billed_night_cannot_be_deleted(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        rsv.night_ids.is_billed = True
        with self.assertRaises(UserError):
            rsv.night_ids.unlink()

    def test_recompute_rejected_when_billed_night_exists(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 15))
        rsv.night_ids[0].is_billed = True
        with self.assertRaises(UserError):
            rsv.check_out = date(2027, 1, 16)

    # --- Aturan 8: siklus status --------------------------------------------
    def test_full_lifecycle_updates_room(self):
        """Skenario 13."""
        rsv = self._make_reservation(
            date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_301.id)
        rsv.action_confirm()
        self.assertEqual(rsv.state, 'confirmed')
        rsv.action_check_in()
        self.assertEqual(rsv.state, 'checked_in')
        self.assertEqual(self.room_301.status, 'occupied')
        rsv.action_check_out()
        self.assertEqual(rsv.state, 'checked_out')
        self.assertEqual(self.room_301.status, 'available')
        self.assertEqual(self.room_301.housekeeping_status, 'dirty')

    def test_check_in_from_pending_rejected(self):
        rsv = self._make_reservation(
            date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_301.id)
        with self.assertRaises(UserError):
            rsv.action_check_in()

    def test_check_in_without_room_rejected(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        rsv.action_confirm()
        with self.assertRaises(UserError):
            rsv.action_check_in()
        self.assertEqual(rsv.state, 'confirmed')

    def test_confirm_only_from_pending(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        rsv.action_confirm()
        with self.assertRaises(UserError):
            rsv.action_confirm()

    def test_check_out_only_from_checked_in(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        rsv.action_confirm()
        with self.assertRaises(UserError):
            rsv.action_check_out()

    def test_cancel_and_no_show_from_pending_or_confirmed(self):
        pending = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        pending.action_cancel()
        self.assertEqual(pending.state, 'cancelled')
        confirmed = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        confirmed.action_confirm()
        confirmed.action_no_show()
        self.assertEqual(confirmed.state, 'no_show')

    def test_cancel_and_no_show_rejected_after_check_in(self):
        rsv = self._make_reservation(
            date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_301.id)
        rsv.action_confirm()
        rsv.action_check_in()
        with self.assertRaises(UserError):
            rsv.action_cancel()
        with self.assertRaises(UserError):
            rsv.action_no_show()

    def test_check_in_rejected_from_cancelled_and_no_show(self):
        for method in ('action_cancel', 'action_no_show'):
            rsv = self._make_reservation(
                date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_301.id)
            getattr(rsv, method)()
            with self.assertRaises(UserError):
                rsv.action_check_in()

    # --- Aturan 9: terkunci setelah check-out -------------------------------
    def test_checked_out_reservation_locked(self):
        rsv = self._make_reservation(
            date(2027, 1, 13), date(2027, 1, 14), room_id=self.room_301.id)
        rsv.action_confirm()
        rsv.action_check_in()
        rsv.action_check_out()
        for vals in ({'check_in': date(2027, 1, 12)},
                     {'check_out': date(2027, 1, 15)},
                     {'room_type_id': self.type_sup.id},
                     {'rate_plan_id': self.plan_dlx.id}):
            with self.assertRaises(UserError):
                rsv.write(vals)

    # --- Hapus reservasi -------------------------------------------------------
    def test_only_pending_or_cancelled_can_be_deleted(self):
        confirmed = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        confirmed.action_confirm()
        with self.assertRaises(UserError):
            confirmed.unlink()
        confirmed.action_cancel()
        confirmed.unlink()
        pending = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        pending.unlink()
        self.assertFalse(pending.exists())

    # --- Aturan 10: Varian A ---------------------------------------------------
    def test_variant_a_one_saturday_night_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_reservation(date(2027, 1, 16), date(2027, 1, 17))

    def test_variant_a_two_nights_including_saturday_ok(self):
        rsv = self._make_reservation(date(2027, 1, 16), date(2027, 1, 18))
        self.assertEqual(rsv.nights, 2)

    def test_variant_a_one_weekday_night_ok(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        self.assertEqual(rsv.nights, 1)

    def test_variant_a_one_friday_night_ok(self):
        """Malam Jumat bukan malam Sabtu."""
        rsv = self._make_reservation(date(2027, 1, 15), date(2027, 1, 16))
        self.assertEqual(rsv.nights, 1)

    def test_variant_a_applies_to_all_states_on_write(self):
        rsv = self._make_reservation(date(2027, 1, 13), date(2027, 1, 14))
        rsv.action_confirm()
        with self.assertRaises(ValidationError):
            rsv.write({'check_in': date(2027, 1, 16), 'check_out': date(2027, 1, 17)})
