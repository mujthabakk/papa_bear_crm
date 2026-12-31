import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:papa_bear_crm/data/crm/crm_controller.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart';

void main() {
  late FakeCrmApi fake;
  late ProviderContainer container;
  CrmController crm() => container.read(crmProvider.notifier);

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    fake = FakeCrmApi();
    container = ProviderContainer(overrides: [apiClientProvider.overrideWithValue(fake.client())]);
  });
  tearDown(() => container.dispose());

  test('reception login loads the branch from the API', () async {
    expect(await crm().login('desk@shop.test', 'secret12'), isNull);
    final state = container.read(crmProvider);
    expect(state.session?.role, UserRole.receptionist);
    expect(state.desk.name, 'MG Road');
    expect(state.shop.name, 'Glow Unisex Salon');
    expect(state.staff.map((s) => s.name), contains('Anu Krishnan'));
    expect(state.todayBills.single.number, 'PB1-1001');
    expect(state.expectedCash, 1550); // the server's drawer cash
    expect(state.services.first.minutes, 30);
    expect(state.notifications.single.title, 'Leave decided');
    expect(fake.called('GET /salary'), isFalse); // pay details are owner only
    expect((await SharedPreferences.getInstance()).getString('crm_token'), '12|token');
  });

  test('a refused login shows the server message', () async {
    fake.replies['POST /auth/login'] = (401, {'success': false, 'status': 401, 'message': 'These details do not match.'});
    expect(await crm().login('desk@shop.test', 'wrong'), 'These details do not match.');
    expect(container.read(crmProvider).session, isNull);
  });

  test('bill sends ids, split payment and the booking', () async {
    await crm().login('desk@shop.test', 'secret12');
    final error = await crm().createBill(
      name: 'Asha Thomas',
      phone: '98950 11111',
      lines: const [
        BillLine(name: 'Haircut', qty: 1, price: 350, staffName: 'Anu Krishnan', serviceId: '1', staffId: '1'),
        BillLine(name: 'Loreal Shampoo 500ml', qty: 1, price: 450, staffName: 'Counter', isProduct: true, productId: '1'),
      ],
      discount: 0,
      tender: const Tender(cash: 200, upi: 350),
      bookingId: '4',
      gender: 'Female',
    );
    expect(error, isNull);
    final body = fake.bodyOf('POST /bills');
    expect(body['branch_id'], 1);
    expect(body['crm_booking_id'], 4);
    expect(body['phone'], '9895011111');
    expect(body['gender'], 'F');
    expect(body['payments'], {'cash': 200.0, 'upi': 350.0, 'card': 0.0});
    expect(body['items'], [
      {'item_type': 'service', 'ref_id': 1, 'qty': 1, 'crm_staff_id': 1},
      {'item_type': 'product', 'ref_id': 1, 'qty': 1},
    ]);
  });

  test('a shop rule (409) comes back as the message', () async {
    await crm().login('desk@shop.test', 'secret12');
    fake.replies['POST /cash/entries'] = (409, {'success': false, 'status': 409, 'message': 'The day is closed.'});
    final error = await crm().addCash(kind: CashKind.cashIn, amount: 100, category: 'Others', reason: 'Float');
    expect(error, 'The day is closed.');
  });

  test('staff advance needs a person', () async {
    await crm().login('desk@shop.test', 'secret12');
    expect(
      await crm().addCash(kind: CashKind.cashOut, amount: 500, category: 'Staff advance', reason: 'Advance'),
      'Choose who takes the advance.',
    );
    expect(
      await crm().addCash(kind: CashKind.cashOut, amount: 500, category: 'Staff advance', reason: 'Advance', staffId: '1'),
      isNull,
    );
    expect(fake.bodyOf('POST /cash/entries')['crm_staff_id'], 1);
  });

  test('availability comes from the server', () async {
    await crm().login('desk@shop.test', 'secret12');
    final answer = await crm().checkAvailability(serviceId: '1', staffId: '1');
    expect(answer.result?.blocked, isTrue);
    expect(answer.result?.options.single.staff.name, 'Meera S');
    expect(answer.result?.options.single.now, isTrue);
  });

  test('reception cannot open a paused branch; owner can', () async {
    await crm().login('desk@shop.test', 'secret12');
    expect(await crm().switchBranch('2'), 'Edappally is paused. Ask the owner to open it.');

    await crm().logout();
    expect(container.read(crmProvider).session, isNull);
    await crm().login('owner@shop.test', 'secret12');
    expect(container.read(crmProvider).monthProfit, -70705);
    expect(await crm().switchBranch('2'), isNull);
    expect(container.read(crmProvider).desk.name, 'Edappally');
  });

  test('a saved token opens the shop at start', () async {
    SharedPreferences.setMockInitialValues({'crm_token': '12|token'});
    await crm().restore();
    expect(container.read(crmProvider).session?.displayName, 'Reception Desk');
  });
}
