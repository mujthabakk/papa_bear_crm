import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:papa_bear_crm/data/api/api_client.dart';

/// A pretend `/api/crm/v1` that answers with the samples of the backend guide
/// (30 Dec 2026) and records every request.
class FakeCrmApi {
  final requests = <http.Request>[];

  /// Overrides for one test: 'POST /bills' -> (status, body).
  final replies = <String, (int, Object?)>{};

  ApiClient client() => ApiClient(client: MockClient(_handle), baseUrl: 'https://crm.test/api/crm/v1');

  Map<String, dynamic> bodyOf(String route) {
    final hit = requests.lastWhere((r) => '${r.method} ${_path(r.url)}' == route);
    return jsonDecode(hit.body) as Map<String, dynamic>;
  }

  bool called(String route) => requests.any((r) => '${r.method} ${_path(r.url)}' == route);

  static String _path(Uri url) => url.path.replaceFirst('/api/crm/v1', '');

  Future<http.Response> _handle(http.Request request) async {
    requests.add(request);
    final route = '${request.method} ${_path(request.url)}';
    final override = replies[route];
    if (override != null) return _json(override.$1, override.$2);
    if (route.startsWith('GET /reports/')) {
      return _json(200, {'success': true, 'status': 200, 'message': 'Report', 'data': {
        'key': route.split('/').last, 'title': 'Report', 'period': 'today',
        'rows': [{'title': 'Anu Krishnan', 'value': 1150, 'value_text': '₹1,150', 'meta': '2 services', 'link': {'type': 'staff', 'id': 1}}],
        'total': {'label': 'Total', 'value': 1150, 'value_text': '₹1,150'},
      }});
    }
    final data = _data(route, request);
    if (data == _missing) return _json(404, {'success': false, 'status': 404, 'message': 'Not found: $route', 'data': null});
    return _json(200, {'success': true, 'status': 200, 'message': 'OK', 'data': data});
  }

  static const _missing = Object();

  static http.Response _json(int status, Object? body) =>
      http.Response(jsonEncode(body), status, headers: {'content-type': 'application/json'});

  static Map<String, dynamic> paged(List<Object> rows) =>
      {'current_page': 1, 'data': rows, 'last_page': 1, 'per_page': 200, 'total': rows.length};

  String _today() {
    final india = DateTime.now().toUtc().add(const Duration(hours: 5, minutes: 30));
    return apiDate(india);
  }

  Object? _data(String route, http.Request request) {
    final today = _today();
    switch (route) {
      case 'POST /auth/login':
        final email = (jsonDecode(request.body) as Map)['email'];
        final owner = email == 'owner@shop.test';
        return {'token': '12|token', 'token_type': 'Bearer', 'user': user(owner: owner)};
      case 'GET /auth/me':
        return {'user': user(owner: false)};
      case 'POST /auth/logout':
        return null;
      case 'GET /shop':
        return {'id': 1, 'name': 'Glow Unisex Salon', 'city': 'Kochi', 'phone': '0484-4002001', 'address': 'MG Road, Ernakulam, Kochi'};
      case 'GET /settings':
        return {'discount_limit_percent': 10, 'receptionist_enabled': true, 'commission_enabled': true, 'commission_percent': 10, 'overtime_rate': 100, 'paid_leave_per_year': 12, 'working_days': 27, 'weekly_off': 'Monday'};
      case 'GET /expense-categories':
        return [
          {'id': 1, 'name': 'Rent', 'system': false},
          {'id': 6, 'name': 'Staff advance', 'system': true},
          {'id': 8, 'name': 'Salary', 'system': true},
        ];
      case 'GET /services':
        return paged([
          {'id': 1, 'name': 'Haircut', 'category': 'Hair', 'duration_minutes': 30, 'price': 350, 'status': 'active'},
          {'id': 2, 'name': 'Hair Colour', 'category': 'Hair', 'duration_minutes': 30, 'price': 1800, 'status': 'active'},
        ]);
      case 'GET /branches':
        return [
          {'id': 1, 'name': 'MG Road', 'address': 'MG Road, Kochi', 'phone': '9847011001', 'status': 'open', 'is_active': true, 'manager': 'Owner', 'opening_cash': 2000, 'bill_prefix': 'PB1', 'bill_sequence': 1001},
          {'id': 2, 'name': 'Edappally', 'address': 'Edappally, Kochi', 'phone': '9847011002', 'status': 'paused', 'is_active': false, 'manager': 'Owner', 'opening_cash': 1000, 'bill_prefix': 'PB2', 'bill_sequence': 1001},
        ];
      case 'GET /users':
        return paged([
          {'id': 2, 'name': 'Reception Desk', 'email': 'desk@shop.test', 'role': 'receptionist', 'status': true, 'crm_branch_id': 1},
          {'id': 3, 'name': 'Shop Owner', 'email': 'owner@shop.test', 'role': 'owner', 'status': true, 'crm_branch_id': 1},
        ]);
      case 'GET /staff':
        return paged([
          {
            'id': 1, 'crm_branch_id': 1, 'name': 'Anu Krishnan', 'phone': '9876501001', 'role': 'Senior Stylist',
            'skills': [{'id': 1, 'name': 'Haircut'}], 'service_ids': [1], 'joining_date': '2025-10-30', 'status': 'active',
            'code': 'EMP-101', 'start_hour': 10, 'end_hour': 19, 'advance_balance': 500, 'pay_kind': 'salary_plus_commission',
            'salary': 22000, 'commission_percent': 10,
            'today': {'status': 'present', 'in_time': '09:30', 'out_time': null, 'late': false},
          },
          {
            'id': 4, 'crm_branch_id': 1, 'name': 'Meera S', 'phone': '9876501010', 'role': 'Stylist',
            'skills': [{'id': 1, 'name': 'Haircut'}], 'joining_date': '2026-12-30', 'status': 'active', 'code': 'EMP-104',
            'start_hour': 10, 'end_hour': 19, 'today': {'status': 'unmarked', 'in_time': null, 'out_time': null, 'late': false},
          },
        ]);
      case 'GET /bookings':
        return paged([
          {
            'id': 1, 'crm_branch_id': 1, 'crm_staff_id': 1, 'crm_service_id': 2, 'customer_name': 'Asha Thomas',
            'phone': '9895011111', 'scheduled_at': '${today}T10:30:00+05:30', 'status': 'booked', 'source': 'phone',
            'duration_minutes': 30, 'ends_at': '${today}T11:00:00+05:30', 'staff': {'id': 1, 'name': 'Anu Krishnan'},
            'service': {'id': 2, 'name': 'Hair Colour'},
          },
        ]);
      case 'GET /bills':
        return paged([bill(today)]);
      case 'GET /cash/day':
        return {'date': today, 'branch_id': 1, 'status': 'open', 'opening': 2000, 'sales_cash': 200, 'sales_upi': 350, 'sales_card': 0, 'cash_in': 0, 'cash_out': 650, 'expected': 1550, 'actual': null, 'difference': null, 'entries': []};
      case 'GET /cash/entries':
        return paged([
          {'id': 2, 'crm_branch_id': 1, 'type': 'out', 'amount': 500, 'category': 'Staff advance', 'note': 'Advance', 'entry_date': today, 'crm_staff_id': 1, 'actor_name': 'Reception Desk', 'reason': 'Advance'},
        ]);
      case 'GET /cash/days' || 'GET /stock/movements' || 'GET /bookings/overrides' || 'GET /leave' || 'GET /customers':
        return paged([]);
      case 'GET /stock':
        return paged([
          {'id': 1, 'crm_branch_id': 1, 'name': 'Loreal Shampoo 500ml', 'brand': 'Loreal', 'category': 'Hair Care', 'unit': 'pcs', 'qty': 30, 'reorder_level': 10, 'cost_price': 280, 'sell_price': 450, 'kind': 'retail', 'status': 'active', 'supplier': 'Hue Traders', 'low': false},
        ]);
      case 'GET /waiting':
        return [];
      case 'GET /attendance':
        return {'date': today, 'from': today, 'to': today, 'branch_id': 1, 'attendance': [
          {'id': 1, 'crm_branch_id': 1, 'crm_staff_id': 1, 'date': today, 'status': 'present', 'in_time': '09:30', 'late': false},
        ], 'staff': []};
      case 'GET /salary':
        return {'rows': [], 'totals': {'net': 0, 'paid': 0, 'unpaid': 0}};
      case 'GET /dashboard/owner':
        return {'month_sales': 2000, 'month_expenses': 48350, 'month_profit': -70705};
      case 'GET /alerts':
        return {...paged([
          {'id': 8, 'type': 'leave', 'title': 'Leave decided', 'body': 'Approved leave for Anu Krishnan.', 'branch_id': 1, 'branch_name': 'MG Road', 'is_read': false},
        ]), 'unread_count': 1};
      case 'GET /activity':
        return paged([]);
      case 'POST /bills':
        return bill(today);
      case 'POST /bookings/availability':
        return {
          'blocked': true, 'headline': 'Walk-in blocked',
          'detail': 'Anu Krishnan has a booking at 12:15. This Haircut would not finish in time. Bookings stay first.',
          'requested': {'id': 1, 'name': 'Anu Krishnan'},
          'options': [{'crm_staff_id': 4, 'name': 'Meera S', 'start': '${today}T12:00:00+05:30', 'now': true, 'label': 'Free now'}],
        };
      case 'POST /cash/entries' || 'POST /attendance/mark' || 'POST /salary/1/paid':
        return {'id': 99};
    }
    return _missing;
  }

  static Map<String, Object?> user({required bool owner}) => {
    'id': owner ? 3 : 2,
    'name': owner ? 'Shop Owner' : 'Reception Desk',
    'email': owner ? 'owner@shop.test' : 'desk@shop.test',
    'status': true,
    'role': owner ? 'owner' : 'receptionist',
    'crm_branch_id': 1,
    'branch': {'id': 1, 'name': 'MG Road', 'status': 'open'},
    'user_type': {'id': owner ? 2 : 3, 'slug': owner ? 'manager' : 'receptionist'},
  };

  static Map<String, Object?> bill(String today) => {
    'id': 2, 'crm_branch_id': 1, 'bill_no': 'PB1-1001', 'crm_customer_id': 1, 'customer_name': 'Asha Thomas',
    'phone': '9895011111', 'subtotal': 800, 'discount': 0, 'tax': 0, 'total': 800, 'paid': 550, 'pay_mode': 'mixed',
    'status': 'open', 'billed_at': '${today}T12:00:00+05:30', 'crm_booking_id': 4, 'source': 'online',
    'payments': {'cash': 200, 'upi': 350, 'card': 0}, 'balance': 250,
    'items': [
      {'id': 3, 'item_type': 'service', 'ref_id': 1, 'name': 'Haircut', 'qty': 1, 'unit_price': 350, 'line_total': 350, 'crm_staff_id': 1, 'staff': {'id': 1, 'name': 'Anu Krishnan'}},
      {'id': 4, 'item_type': 'product', 'ref_id': 1, 'name': 'Loreal Shampoo 500ml', 'qty': 1, 'unit_price': 450, 'line_total': 450},
    ],
  };
}
