# -*- coding: utf-8 -*-
{
    'name': 'Hotel Sulawesi Surabaya',
    'version': '18.0.1.0.0',
    'summary': 'Reservasi kamar, tarif musiman, dan status kamar hotel',
    'description': """
HotelPro — Hotel Sulawesi Surabaya
==================================
* Master tipe kamar, kamar fisik, rate plan, tarif musiman, dan override tarif.
* Reservasi dengan rincian tarif per malam dan biaya tamu tambahan.
* Siklus status: Pending, Confirmed, Check-in, Check-out, Dibatalkan, No-show.
* Varian A: reservasi yang mencakup malam Sabtu wajib minimal 2 malam.
    """,
    'category': 'Services/Hotel',
    'author': 'HotelPro',
    'license': 'LGPL-3',
    'depends': ['base', 'mail'],
    'data': [
        'security/hotel_security.xml',
        'security/ir.model.access.csv',
        'data/hotel_data.xml',
        'views/hotel_room_type_views.xml',
        'views/hotel_room_views.xml',
        'views/hotel_rate_plan_views.xml',
        'views/hotel_reservation_views.xml',
        'views/hotel_menus.xml',
    ],
    'demo': [
        'data/hotel_demo.xml',
    ],
    'application': True,
    'installable': True,
}
