import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:papa_bear_crm/app/papa_bear_app.dart';
import 'package:papa_bear_crm/app/router.dart';
import 'package:papa_bear_crm/core/navigation/destinations.dart';
import 'package:papa_bear_crm/data/crm/crm_controller.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  Widget app(FakeCrmApi fake) => ProviderScope(
    overrides: [apiClientProvider.overrideWithValue(fake.client())],
    child: const PapaBearApp(),
  );

  testWidgets('login asks for email and password', (tester) async {
    await tester.pumpWidget(app(FakeCrmApi()));
    await tester.pumpAndSettle();
    expect(find.text('PapaBear'), findsWidgets);
    expect(find.text('Email'), findsOneWidget);
    expect(find.text('Password'), findsOneWidget);
  });

  testWidgets('reception login opens the counter', (tester) async {
    tester.view.physicalSize = const Size(1280, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(app(FakeCrmApi()));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).at(0), 'desk@shop.test');
    await tester.enterText(find.byType(TextField).at(1), 'secret12');
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();
    expect(find.text('Counter'), findsWidgets);
    expect(find.text('Cash in hand'), findsOneWidget);
    expect(find.text('₹1,550'), findsWidgets);
  });

  for (final owner in [false, true]) {
    testWidgets('every ${owner ? 'owner' : 'reception'} page opens on API data', (tester) async {
      tester.view.physicalSize = const Size(1400, 1000);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(app(FakeCrmApi()));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).at(0), owner ? 'owner@shop.test' : 'desk@shop.test');
      await tester.enterText(find.byType(TextField).at(1), 'secret12');
      await tester.tap(find.text('Sign in'));
      await tester.pumpAndSettle();

      final router = ProviderScope.containerOf(tester.element(find.byType(PapaBearApp))).read(routerProvider);
      final prefix = owner ? '/owner' : '/reception';
      final paths = [
        for (final dest in owner ? ownerDestinations : receptionDestinations) dest.path,
        '$prefix/bills/2',
        '$prefix/bookings/1',
        '$prefix/stock/1',
        '$prefix/notifications/8',
        if (owner) ...['/owner/staff/1', '/owner/reports/staff-sales', '/owner/profit/sales'] else '/reception/today/daily-sales',
      ];
      for (final path in paths) {
        router.go(path);
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull, reason: path);
      }
    });
  }
}
