# -*- coding: utf-8 -*-
"""Skenario anti double booking, lihat docs/uji/anti-double-booking.md."""
from datetime import date, timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

# Potongan pesan tiap aturan, agar test tidak lolos karena aturan lain.
FULL = 'penuh pada tanggal'
ROOM_TAKEN = 'sudah dipakai reservasi'
VARIANT_A = 'malam Sabtu'


def des(day):
    return date(2030, 12, day)


@tagged('post_install', '-at_install')
class TestOverbooking(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        idr = cls.env.ref('base.IDR')
        cls.guest = cls.env['res.partner'].create({'name': 'Tamu Uji Anti-Overbooking'})

        def make_type(name, code, max_occupancy, rate, rooms):
            room_type = cls.env['hotel.room.type'].create({
                'name': name, 'code': code, 'base_occupancy': 2,
                'max_occupancy': max_occupancy, 'currency_id': idr.id, 'base_rate': rate,
            })
            cls.env['hotel.rate.plan'].create({
                'name': 'BAR', 'code': 'BAR', 'room_type_id': room_type.id,
                'currency_id': idr.id, 'base_rate': rate, 'is_default': True,
            })
            records = cls.env['hotel.room'].create([
                {'name': number, 'room_type_id': room_type.id, 'status': status}
                for number, status in rooms])
            return room_type, records

        cls.type_dlx, _rooms = make_type(
            'Deluxe Uji', 'DLX-UJI', 4, 850000, [('U101', 'available')])
        cls.type_sup, rooms_sup = make_type(
            'Superior Uji', 'SUP-UJI', 3, 600000,
            [('U201', 'available'), ('U202', 'maintenance')])
        cls.type_ste, rooms_ste = make_type(
            'Suite Uji', 'STE-UJI', 4, 1450000,
            [('U301', 'available'), ('U302', 'available')])
        cls.room_202 = rooms_sup[1]
        cls.room_301, cls.room_302 = rooms_ste

    def _book(self, check_in, check_out, room_type=None, **vals):
        return self.env['hotel.reservation'].create(dict({
            'partner_id': self.guest.id,
            'room_type_id': (room_type or self.type_dlx).id,
            'check_in': des(check_in),
            'check_out': des(check_out),
        }, **vals))

    def _confirmed(self, check_in, check_out, room_type=None, **vals):
        rsv = self._book(check_in, check_out, room_type, **vals)
        rsv.action_confirm()
        return rsv

    def _confirmed_count(self):
        return self.env['hotel.reservation'].search_count([
            ('room_type_id', '=', self.type_dlx.id), ('state', '=', 'confirmed')])

    def _assert_rejected(self, message, func, *args, **kwargs):
        # assertRaises (bukan assertRaisesRegex): hanya ini yang dibungkus savepoint oleh Odoo,
        # sehingga data yang ditolak ikut di-rollback.
        with self.assertRaises(ValidationError) as error:
            func(*args, **kwargs)
        self.assertIn(message, str(error.exception))

    # --- A. Partisi tanggal (acuan: Confirmed 10-12 Des) ----------------
    def _assert_partition_accepted(self, check_in, check_out):
        self._confirmed(10, 12)
        self.assertEqual(self._confirmed(check_in, check_out).state, 'confirmed')
        self.assertEqual(self._confirmed_count(), 2)

    def _assert_partition_rejected(self, check_in, check_out, full_date):
        self._confirmed(10, 12)
        # Pending dibuat di luar assertRaises: yang ditolak harus konfirmasinya.
        pending = self._book(check_in, check_out)
        self._assert_rejected('%s %s' % (FULL, full_date), pending.action_confirm)
        self.assertEqual(pending.state, 'pending')
        self.assertEqual(self._confirmed_count(), 1)

    def test_01_before(self):
        self._assert_partition_accepted(7, 9)

    def test_02_touching_before(self):
        self._assert_partition_accepted(8, 10)

    def test_03_overlap_front(self):
        self._assert_partition_rejected(9, 11, '10 Des 2030')

    def test_04_exact_same(self):
        self._assert_partition_rejected(10, 12, '10 Des 2030')

    def test_05_inside(self):
        self._assert_partition_rejected(10, 11, '10 Des 2030')

    def test_06_overlap_back(self):
        self._assert_partition_rejected(11, 13, '11 Des 2030')

    def test_07_touching_after(self):
        self._assert_partition_accepted(12, 14)

    def test_08_after(self):
        self._assert_partition_accepted(13, 15)

    # --- B. Status dan hold ---------------------------------------------
    def test_09_cancelled_holds_nothing(self):
        self._confirmed(10, 12).action_cancel()
        self.assertEqual(self._confirmed(10, 12).state, 'confirmed')

    def test_10_no_show_holds_nothing(self):
        self._confirmed(10, 12).action_no_show()
        self.assertEqual(self._confirmed(10, 12).state, 'confirmed')

    def test_11_expired_and_active_hold(self):
        now = fields.Datetime.now()
        pending = self._book(10, 12, hold_until=now - timedelta(days=1))
        other = self._confirmed(10, 12)
        self.assertEqual(other.state, 'confirmed')
        other.action_cancel()
        pending.hold_until = now + timedelta(days=1)
        self._assert_rejected(FULL, self._confirmed, 10, 12)

    # --- C. Kamar tidak dijual dan kamar fisik ---------------------------
    def test_12_unsellable_room_not_counted(self):
        self._confirmed(10, 12, self.type_sup)
        for status in ('maintenance', 'blocked'):
            self.room_202.status = status
            self._assert_rejected(FULL, self._confirmed, 10, 12, self.type_sup)

    def test_13_same_physical_room(self):
        self._confirmed(10, 12, self.type_ste, room_id=self.room_301.id)
        self._assert_rejected(
            ROOM_TAKEN, self._confirmed, 11, 13, self.type_ste, room_id=self.room_301.id)
        other = self._confirmed(11, 13, self.type_ste, room_id=self.room_302.id)
        self.assertEqual(other.state, 'confirmed')
        self._assert_rejected(ROOM_TAKEN, other.write, {'room_id': self.room_301.id})

    # --- D. Ubah reservasi -----------------------------------------------
    def test_14_extend_and_shorten(self):
        first = self._confirmed(10, 12)
        self._confirmed(12, 14)
        self._assert_rejected(FULL, first.write, {'check_out': des(13)})
        first.write({'check_out': des(11)})
        self.assertEqual(first.check_out, des(11))

    def test_15_change_to_full_room_type(self):
        self._confirmed(10, 12)
        other = self._confirmed(10, 12, self.type_sup)
        self._assert_rejected(FULL, other.write, {
            'room_type_id': self.type_dlx.id,
            'rate_plan_id': self.type_dlx.rate_plan_ids.id,
        })

    # --- E. Interaksi dengan Varian A ------------------------------------
    def test_16_weekend_with_variant_a(self):
        self._confirmed(15, 17)
        self._assert_rejected(VARIANT_A, self._confirmed, 14, 15)
        self._assert_rejected(FULL, self._confirmed, 14, 16)
        self.assertEqual(self._confirmed(13, 15).state, 'confirmed')

    # --- Tambahan --------------------------------------------------------
    def test_touching_stays_in_same_physical_room(self):
        self._confirmed(10, 12, self.type_ste, room_id=self.room_301.id)
        other = self._confirmed(12, 14, self.type_ste, room_id=self.room_301.id)
        self.assertEqual(other.state, 'confirmed')

    def test_touching_before_in_same_physical_room(self):
        self._confirmed(10, 12, self.type_ste, room_id=self.room_301.id)
        earlier = self._confirmed(8, 10, self.type_ste, room_id=self.room_301.id)
        self.assertEqual(earlier.state, 'confirmed')

    def test_room_type_row_locked_for_update(self):
        rsv = self._book(10, 12)
        cr = self.env.cr
        with patch.object(cr, 'execute', wraps=cr.execute) as spy:
            rsv.action_confirm()
        locks = [
            call for call in spy.call_args_list
            if 'FROM hotel_room_type' in str(call.args[0])
            and 'FOR UPDATE' in str(call.args[0])
        ]
        self.assertTrue(locks, 'SELECT ... FOR UPDATE tidak dipanggil.')
        self.assertEqual(locks[0].args[1], ((self.type_dlx.id,),))
