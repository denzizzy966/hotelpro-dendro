# -*- coding: utf-8 -*-
from datetime import timedelta

from babel.dates import format_date

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

# Field yang memicu penghitungan ulang baris malam (aturan 6).
NIGHT_TRIGGER_FIELDS = {'check_in', 'check_out', 'room_type_id', 'rate_plan_id', 'adults', 'children'}
# Field yang terkunci setelah check-out (aturan 9).
CHECKED_OUT_LOCKED_FIELDS = NIGHT_TRIGGER_FIELDS
# Perubahan field ini pada reservasi pemegang stok memicu cek ulang ketersediaan (aturan 14).
AVAILABILITY_FIELDS = {'check_in', 'check_out', 'room_type_id', 'room_id', 'hold_until'}
# Status yang selalu memegang stok; Pending hanya selama hold aktif (aturan 12).
STOCK_STATES = ('confirmed', 'checked_in', 'checked_out')
# Status kamar fisik yang tidak dapat dijual (aturan 13).
UNSELLABLE_ROOM_STATUSES = ('maintenance', 'blocked')


class HotelReservation(models.Model):
    _name = 'hotel.reservation'
    _description = 'Reservasi Kamar'
    _inherit = ['mail.thread']
    _order = 'check_in desc, id desc'

    name = fields.Char(
        string='Nomor Reservasi', required=True, copy=False, readonly=True,
        default='/', index=True)
    partner_id = fields.Many2one(
        'res.partner', string='Tamu', required=True, tracking=True, ondelete='restrict')
    room_type_id = fields.Many2one(
        'hotel.room.type', string='Tipe Kamar', required=True, tracking=True,
        ondelete='restrict')
    rate_plan_id = fields.Many2one(
        'hotel.rate.plan', string='Rate Plan', required=True, tracking=True,
        compute='_compute_rate_plan_id', store=True, readonly=False, precompute=True,
        ondelete='restrict')
    room_id = fields.Many2one(
        'hotel.room', string='Kamar Fisik', tracking=True, ondelete='restrict')
    check_in = fields.Date(string='Check-in', required=True, tracking=True)
    check_out = fields.Date(string='Check-out', required=True, tracking=True)
    nights = fields.Integer(string='Jumlah Malam', compute='_compute_nights', store=True)
    adults = fields.Integer(string='Dewasa', default=1, tracking=True)
    children = fields.Integer(string='Anak', default=0, tracking=True)
    state = fields.Selection([
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('checked_in', 'Check-in'),
        ('checked_out', 'Check-out'),
        ('cancelled', 'Dibatalkan'),
        ('no_show', 'No-show'),
    ], string='Status', default='pending', required=True, copy=False, tracking=True)
    hold_until = fields.Datetime(string='Batas Hold', copy=False, tracking=True)
    currency_id = fields.Many2one(
        related='rate_plan_id.currency_id', string='Mata Uang', store=True)
    night_ids = fields.One2many(
        'hotel.reservation.night', 'reservation_id', string='Rincian Malam')
    total_room_rate = fields.Monetary(
        string='Total Tarif Kamar', currency_field='currency_id',
        compute='_compute_totals', store=True)
    total_extra_charge = fields.Monetary(
        string='Total Biaya Tamu Tambahan', currency_field='currency_id',
        compute='_compute_totals', store=True)
    total_amount = fields.Monetary(
        string='Total', currency_field='currency_id',
        compute='_compute_totals', store=True)

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends('room_type_id')
    def _compute_rate_plan_id(self):
        for rec in self:
            plans = rec.room_type_id.rate_plan_ids
            if rec.rate_plan_id and rec.rate_plan_id in plans:
                continue
            rec.rate_plan_id = plans.filtered('is_default')[:1] or plans[:1]

    @api.depends('check_in', 'check_out')
    def _compute_nights(self):
        for rec in self:
            if rec.check_in and rec.check_out:
                rec.nights = (rec.check_out - rec.check_in).days
            else:
                rec.nights = 0

    @api.depends('night_ids.room_rate', 'night_ids.extra_charge', 'night_ids.subtotal')
    def _compute_totals(self):
        for rec in self:
            rec.total_room_rate = sum(rec.night_ids.mapped('room_rate'))
            rec.total_extra_charge = sum(rec.night_ids.mapped('extra_charge'))
            rec.total_amount = sum(rec.night_ids.mapped('subtotal'))

    # ------------------------------------------------------------------
    # Constraint (aturan 1, 4, 5, 10)
    # ------------------------------------------------------------------
    @api.constrains('check_in', 'check_out')
    def _check_dates(self):
        for rec in self:
            if rec.check_in and rec.check_out and rec.check_out <= rec.check_in:
                raise ValidationError(
                    'Tanggal check-out harus setelah tanggal check-in (minimal 1 malam).')

    @api.constrains('adults', 'children', 'room_type_id')
    def _check_guests(self):
        for rec in self:
            if rec.adults < 1:
                raise ValidationError('Jumlah dewasa minimal 1 orang.')
            if rec.children < 0:
                raise ValidationError('Jumlah anak tidak boleh negatif.')
            max_occ = rec.room_type_id.max_occupancy
            if rec.adults + rec.children > max_occ:
                raise ValidationError(
                    'Total tamu (%(total)s) melebihi kapasitas maksimal tipe kamar %(type)s (%(max)s orang).'
                    % {'total': rec.adults + rec.children,
                       'type': rec.room_type_id.name, 'max': max_occ})

    @api.constrains('room_id', 'room_type_id', 'rate_plan_id')
    def _check_room_and_rate_plan(self):
        for rec in self:
            if rec.room_id:
                if rec.room_id.room_type_id != rec.room_type_id:
                    raise ValidationError(
                        'Kamar %(room)s bukan kamar bertipe %(type)s.'
                        % {'room': rec.room_id.name, 'type': rec.room_type_id.name})
                if rec.room_id.status in ('maintenance', 'blocked'):
                    raise ValidationError(
                        'Kamar %(room)s sedang %(status)s dan tidak dapat dipakai.'
                        % {'room': rec.room_id.name,
                           'status': dict(rec.room_id._fields['status'].selection)[rec.room_id.status]})
            if rec.rate_plan_id.room_type_id != rec.room_type_id:
                raise ValidationError(
                    'Rate plan %(plan)s bukan milik tipe kamar %(type)s.'
                    % {'plan': rec.rate_plan_id.name, 'type': rec.room_type_id.name})

    @api.constrains('check_in', 'check_out')
    def _check_weekend_minimum_stay(self):
        """Varian A: reservasi yang mencakup malam Sabtu wajib minimal 2 malam (semua status)."""
        for rec in self:
            if not (rec.check_in and rec.check_out) or rec.check_out <= rec.check_in:
                continue
            nights = (rec.check_out - rec.check_in).days
            stay_dates = (rec.check_in + timedelta(days=i) for i in range(nights))
            if nights < 2 and any(d.weekday() == 5 for d in stay_dates):
                raise ValidationError(
                    'Reservasi yang mencakup malam Sabtu wajib menginap minimal 2 malam.')

    # ------------------------------------------------------------------
    # Ketersediaan (aturan 11-14)
    # ------------------------------------------------------------------
    def _is_holding_stock(self):
        self.ensure_one()
        if self.state in STOCK_STATES:
            return True
        return bool(self.state == 'pending' and self.hold_until
                    and self.hold_until > fields.Datetime.now())

    def _get_overlapping_domain(self):
        """Reservasi lain pemegang stok yang malamnya beririsan dengan reservasi ini."""
        self.ensure_one()
        return [
            ('id', '!=', self.id),
            ('check_in', '<', self.check_out),
            ('check_out', '>', self.check_in),
            '|', ('state', 'in', STOCK_STATES),
            '&', ('state', '=', 'pending'), ('hold_until', '>', fields.Datetime.now()),
        ]

    def _check_availability(self):
        """Tolak bila stok tipe kamar atau kamar fisik sudah terpakai."""
        records = self.filtered(lambda r: r._is_holding_stock())
        if not records:
            return
        records.room_type_id._lock_for_booking()
        for rec in records:
            rec._check_room_type_stock()
            rec._check_physical_room()

    def _check_room_type_stock(self):
        self.ensure_one()
        capacity = self.env['hotel.room'].search_count([
            ('room_type_id', '=', self.room_type_id.id),
            ('status', 'not in', UNSELLABLE_ROOM_STATUSES),
        ])
        others = self.search(
            self._get_overlapping_domain() + [('room_type_id', '=', self.room_type_id.id)])
        for i in range((self.check_out - self.check_in).days):
            night = self.check_in + timedelta(days=i)
            used = len(others.filtered(lambda o: o.check_in <= night < o.check_out))
            if used + 1 > capacity:
                raise ValidationError(
                    'Tipe kamar %(type)s penuh pada tanggal %(date)s.'
                    % {'type': self.room_type_id.name,
                       'date': format_date(night, 'd MMM y', locale='id')})

    def _check_physical_room(self):
        self.ensure_one()
        if not self.room_id:
            return
        other = self.search(
            self._get_overlapping_domain() + [('room_id', '=', self.room_id.id)], limit=1)
        if other:
            raise ValidationError(
                'Kamar %(room)s sudah dipakai reservasi %(name)s pada malam yang beririsan.'
                % {'room': self.room_id.name, 'name': other.name})

    # ------------------------------------------------------------------
    # Baris malam (aturan 2, 3, 6)
    # ------------------------------------------------------------------
    def _get_extra_charge(self):
        """Biaya tamu tambahan per malam; dewasa didahulukan masuk kuota kapasitas dasar."""
        self.ensure_one()
        room_type = self.room_type_id
        extra_adults = max(0, self.adults - room_type.base_occupancy)
        remaining_quota = max(0, room_type.base_occupancy - self.adults)
        extra_children = max(0, self.children - remaining_quota)
        return (extra_adults * room_type.extra_adult_charge
                + extra_children * room_type.extra_child_charge)

    def _generate_nights(self):
        Night = self.env['hotel.reservation.night']
        for rec in self:
            if rec.night_ids.filtered('is_billed'):
                raise UserError(
                    'Reservasi %s tidak dapat dihitung ulang karena sudah ada malam yang ditagihkan.'
                    % rec.name)
            rec.night_ids.unlink()
            if not (rec.check_in and rec.check_out) or rec.check_out <= rec.check_in:
                continue
            extra_charge = rec._get_extra_charge()
            Night.create([{
                'reservation_id': rec.id,
                'date': rec.check_in + timedelta(days=i),
                'room_rate': rec.rate_plan_id.get_rate_for_date(rec.check_in + timedelta(days=i)),
                'extra_charge': extra_charge,
            } for i in range((rec.check_out - rec.check_in).days)])

    # ------------------------------------------------------------------
    # ORM
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('hotel.reservation') or '/'
        records = super().create(vals_list)
        records._generate_nights()
        records._check_availability()
        return records

    def write(self, vals):
        trigger_in_vals = NIGHT_TRIGGER_FIELDS & vals.keys()
        old_values = {}
        if trigger_in_vals:
            for rec in self:
                old_values[rec.id] = {f: rec[f] for f in trigger_in_vals}
        availability_in_vals = AVAILABILITY_FIELDS & vals.keys()
        before = {
            rec.id: (rec._is_holding_stock(), rec.state,
                     {f: rec[f] for f in availability_in_vals})
            for rec in self
        }
        if CHECKED_OUT_LOCKED_FIELDS & vals.keys():
            if self.filtered(lambda r: r.state == 'checked_out'):
                raise UserError(
                    'Reservasi yang sudah Check-out tidak boleh diubah tanggal, tipe kamar, '
                    'rate plan, atau jumlah tamunya.')
        res = super().write(vals)
        if trigger_in_vals:
            changed = self.filtered(
                lambda r: any(r[f] != old_values[r.id][f] for f in trigger_in_vals))
            if changed:
                changed._generate_nights()

        def needs_check(rec):
            held, state, values = before[rec.id]
            # Perpindahan antar status pemegang stok (mis. check-out) tidak dicek ulang,
            # kecuali konfirmasi.
            return (not held
                    or (rec.state == 'confirmed' and state != 'confirmed')
                    or any(rec[f] != value for f, value in values.items()))

        self.filtered(needs_check)._check_availability()
        return res

    def unlink(self):
        if self.filtered(lambda r: r.state not in ('pending', 'cancelled')):
            raise UserError('Hanya reservasi berstatus Pending atau Dibatalkan yang boleh dihapus.')
        return super().unlink()

    # ------------------------------------------------------------------
    # Siklus status (aturan 8)
    # ------------------------------------------------------------------
    def _assert_state(self, allowed_states, action_label):
        state_labels = dict(self._fields['state'].selection)
        for rec in self:
            if rec.state not in allowed_states:
                raise UserError(
                    'Reservasi %(name)s berstatus %(state)s sehingga tidak dapat di-%(action)s. '
                    'Aksi ini hanya untuk status: %(allowed)s.'
                    % {'name': rec.name, 'state': state_labels[rec.state],
                       'action': action_label,
                       'allowed': ', '.join(state_labels[s] for s in allowed_states)})

    def action_confirm(self):
        self._assert_state(('pending',), 'konfirmasi')
        self.write({'state': 'confirmed'})

    def action_check_in(self):
        self._assert_state(('confirmed',), 'check-in')
        for rec in self:
            if not rec.room_id:
                raise UserError(
                    'Pilih kamar fisik terlebih dahulu sebelum check-in (reservasi %s).' % rec.name)
        for rec in self:
            rec.room_id.status = 'occupied'
        self.write({'state': 'checked_in'})

    def action_check_out(self):
        self._assert_state(('checked_in',), 'check-out')
        for rec in self:
            rec.room_id.write({'status': 'available', 'housekeeping_status': 'dirty'})
        self.write({'state': 'checked_out'})

    def action_cancel(self):
        self._assert_state(('pending', 'confirmed'), 'batalkan')
        self.write({'state': 'cancelled'})

    def action_no_show(self):
        self._assert_state(('pending', 'confirmed'), 'tandai no-show')
        self.write({'state': 'no_show'})
