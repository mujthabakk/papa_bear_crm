import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:papa_bear_crm/data/api/api_client.dart';
import 'package:papa_bear_crm/data/api/mappers.dart';
import 'package:papa_bear_crm/data/models/models.dart';

import 'fake_api.dart';

ApiClient _client(Future<http.Response> Function(http.Request) handler) =>
    ApiClient(baseUrl: 'https://crm.test/api/crm/v1', client: MockClient(handler));

http.Response _json(int status, Object body) => http.Response(jsonEncode(body), status);

void main() {
  group('ApiClient', () {
    test('returns data and sends the token', () async {
      late http.Request seen;
      final api = _client((request) async {
        seen = request;
        return _json(200, {'success': true, 'status': 200, 'message': 'Shop', 'data': {'id': 1}});
      })..token = '12|abc';
      expect(await api.get('/shop', {'branch_id': 1, 'search': null}), {'id': 1});
      expect(seen.headers['Authorization'], 'Bearer 12|abc');
      expect(seen.url.toString(), 'https://crm.test/api/crm/v1/shop?branch_id=1');
    });

    test('422 shows the first field error', () async {
      final api = _client((_) async => _json(422, {
        'success': false, 'status': 422, 'message': 'Wrong input', 'data': null,
        'errors': {'phone': ['Enter a 10-digit phone number.']},
      }));
      await expectLater(
        api.post('/bills', {}),
        throwsA(isA<ApiException>().having((e) => e.display, 'display', 'Enter a 10-digit phone number.')),
      );
    });

    test('401 tells the app to sign out', () async {
      var signedOut = false;
      final api = _client((_) async => _json(401, {'success': false, 'status': 401, 'message': 'Unauthenticated.'}))
        ..onUnauthorized = () => signedOut = true;
      await expectLater(api.get('/auth/me'), throwsA(isA<ApiException>()));
      expect(signedOut, isTrue);
    });

    test('all() reads every page', () async {
      final api = _client((request) async {
        final page = int.parse(request.url.queryParameters['page']!);
        return _json(200, {'success': true, 'data': {'current_page': page, 'last_page': 2, 'data': [{'id': page}]}});
      });
      expect(await api.all('/customers'), [{'id': 1}, {'id': 2}]);
    });

    test('no connection gives a plain message', () async {
      final api = _client((_) async => throw http.ClientException('offline'));
      await expectLater(api.get('/shop'), throwsA(isA<ApiException>().having((e) => e.status, 'status', 0)));
    });
  });

  group('mappers', () {
    test('India time stays India time whatever the device zone', () {
      final t = shopTime('2026-12-30T10:30:00+05:30')!;
      expect([t.hour, t.minute], [10, 30]);
      expect(shopTime('2026-12-30T05:00:00.000000Z')!.hour, 10);
      expect(apiDateTime(DateTime(2026, 12, 30, 9, 5)), '2026-12-30T09:05:00+05:30');
    });

    test('bill keeps split payment and the server balance', () {
      final bill = billOf(FakeCrmApi.bill('2026-12-30'));
      expect(bill.number, 'PB1-1001');
      expect(bill.tender.cash, 200);
      expect(bill.tender.upi, 350);
      expect(bill.total, 800);
      expect(bill.balance, 250);
      expect(bill.lines.first.serviceId, '1');
      expect(bill.lines.first.staffName, 'Anu Krishnan');
      expect(bill.lines.last.isProduct, isTrue);
      expect(bill.source, BookingSource.online);
    });

    test('names differ from the app enums', () {
      expect(bookingStatusOf('booked'), BookingStatus.upcoming);
      expect(bookingStatusOf('done'), BookingStatus.completed);
      expect(bookingStatusName(BookingStatus.noShow), 'no_show');
      expect(markOf('half'), AttendanceMark.halfDay);
      expect(markName(AttendanceMark.weeklyOff), 'weekly_off');
      expect(sourceOf('phone'), BookingSource.online);
      expect(payKindName(PayKind.salaryPlusCommission), 'salary_plus_commission');
    });

    test('salary shows the server amounts', () {
      final slip = salaryOf({
        'id': 1, 'month': '2026-12', 'status': 'draft', 'pay_kind': 'salary_plus_commission', 'monthly_salary': 22000,
        'base': 22000, 'commission': 115, 'advance_recovery': 500, 'gross': 22115, 'deductions': 500, 'net': 21615,
        'staff': {'id': 1, 'name': 'Anu Krishnan'},
      });
      expect(slip.staffId, '1');
      expect(slip.status, SalaryStatus.unpaid);
      expect(slip.net, 21615);
      expect(slip.month, DateTime(2026, 12));
    });

    test('staff skills come as service names', () {
      final member = staffOf({'id': 1, 'name': 'Anu', 'skills': [{'id': 3, 'name': 'Glow Facial'}], 'status': 'active', 'today': {'status': 'half'}});
      expect(member.skills, ['Glow Facial']);
      expect(member.today, AttendanceMark.halfDay);
    });

    test('paused branch is closed for reception', () {
      expect(branchOf({'id': 2, 'status': 'paused', 'is_active': false}).open, isFalse);
      expect(branchOf({'id': 1, 'status': 'open', 'is_active': true}).open, isTrue);
    });
  });
}
