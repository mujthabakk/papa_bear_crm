import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:papa_bear_crm/core/format/pb_format.dart';
import 'package:papa_bear_crm/data/api/api_client.dart';
import 'package:papa_bear_crm/data/api/mappers.dart';
import 'package:papa_bear_crm/data/crm/crm_state.dart';
import 'package:papa_bear_crm/data/models/models.dart';
import 'package:shared_preferences/shared_preferences.dart';

export 'package:papa_bear_crm/data/models/models.dart';

final apiClientProvider = Provider<ApiClient>((ref) => ApiClient());

final crmProvider = NotifierProvider<CrmController, CrmState>(CrmController.new);

/// Opens the saved login (if any) when the app starts.
final crmBootProvider = FutureProvider<void>((ref) => ref.read(crmProvider.notifier).restore());

/// Result of a call that creates a booking.
typedef BookingResult = ({String? bookingId, String? error});

/// State of the shop, loaded from `/api/crm/v1`.
///
/// Every action calls the API, then loads the branch again, so totals, stock,
/// customers, salary, alerts and the activity log always come from the server.
/// Actions return `null` when they worked, or a message for a toast.
class CrmController extends Notifier<CrmState> {
  static const _tokenKey = 'crm_token';
  static const _branchKey = 'crm_branch';

  ApiClient get _api => ref.read(apiClientProvider);

  @override
  CrmState build() {
    _api.onUnauthorized = () {
      if (state.session != null) unawaited(_signedOut());
    };
    return _empty();
  }

  static CrmState _empty() => CrmState(
    session: null,
    shop: settingsOf(const {}, const {}, const []),
    services: const [],
    branches: [branchOf(const {})],
    activeBranchId: '',
    activity: const [],
    notifications: const [],
  );

  bool get _owner => state.session?.isOwner ?? false;
  Object get _branch => apiId(state.activeBranchId);

  // ------------------------------------------------------------------ session

  /// Signs in with the saved token, if there is one.
  Future<void> restore() async {
    final prefs = await _prefs();
    final token = prefs?.getString(_tokenKey);
    if (token == null || token.isEmpty) return;
    _api.token = token;
    try {
      final data = await _api.get('/auth/me') as Json;
      await _open(_userOf(data), preferredBranch: prefs?.getString(_branchKey));
    } on ApiException catch (e) {
      if (e.unauthorized) await _forget();
    }
  }

  Future<String?> login(String email, String password) async {
    if (email.trim().isEmpty || password.isEmpty) return 'Enter the email and password.';
    try {
      final data = await _api.post('/auth/login', {'email': email.trim(), 'password': password}) as Json;
      _api.token = data['token'] as String?;
      (await _prefs())?.setString(_tokenKey, _api.token ?? '');
      await _open(_userOf(data), preferredBranch: (await _prefs())?.getString(_branchKey));
      return null;
    } on ApiException catch (e) {
      if (state.session == null) _api.token = null;
      return e.display;
    }
  }

  Future<void> logout() async {
    try {
      await _api.post('/auth/logout');
    } on ApiException {
      // The token is dropped either way.
    }
    await _signedOut();
  }

  Json _userOf(Json data) => (data['user'] as Map<String, dynamic>?) ?? data;

  Future<void> _signedOut() async {
    await _forget();
    if (ref.mounted) state = _empty();
  }

  Future<void> _forget() async {
    _api.token = null;
    (await _prefs())?.remove(_tokenKey);
  }

  Future<SharedPreferences?> _prefs() async {
    try {
      return await SharedPreferences.getInstance();
    } catch (_) {
      return null;
    }
  }

  /// Loads the shop for [user]. The session is set last, so the router opens
  /// the home page only when the data is there.
  Future<void> _open(Json user, {String? preferredBranch}) async {
    final session = sessionOf(user);
    final shop = await _loadShop(session.isOwner);
    if (!ref.mounted) return;
    final branches = shop.branches;
    String pick(String? id) =>
        branches.any((b) => b.id == id && (session.isOwner || b.open)) ? id! : '';
    var active = pick(preferredBranch);
    if (active.isEmpty) active = pick(session.branchId);
    if (active.isEmpty && branches.isNotEmpty) active = branches.first.id;
    state = shop.copyWith(activeBranchId: active);
    await _loadDesk(owner: session.isOwner);
    if (!ref.mounted) return;
    state = state.copyWith(session: session);
  }

  /// Reloads everything: shop, settings, branches and the active branch.
  Future<void> refresh() async {
    final session = state.session;
    if (session == null) return;
    final shop = await _loadShop(session.isOwner);
    if (!ref.mounted || state.session == null) return;
    final active = shop.branches.any((b) => b.id == state.activeBranchId)
        ? state.activeBranchId
        : shop.branches.first.id;
    state = shop.copyWith(session: session, activeBranchId: active);
    await _loadDesk(owner: session.isOwner);
  }

  Future<CrmState> _loadShop(bool owner) async {
    final results = await Future.wait<dynamic>([
      _api.get('/shop'),
      _soft(_api.get('/settings'), const <String, dynamic>{}),
      _soft(_api.get('/expense-categories'), const []),
      _api.all('/services', {'status': 'active'}),
      _api.get('/branches'),
      owner ? _soft(_api.all('/users'), const <Json>[]) : Future.value(const <Json>[]),
    ]);
    final categories = [for (final c in (results[2] as List).whereType<Map>()) '${c['name']}'];
    final branches = [for (final b in (results[4] as List).whereType<Map<String, dynamic>>()) branchOf(b)];
    // Keep loaded lists of branches we already have, so switching back is instant.
    final known = {for (final b in state.branches) b.id: b};
    return state.copyWith(
      shop: settingsOf(results[0] as Json, results[1] as Json, categories),
      services: [for (final s in results[3] as List<Json>) serviceOf(s)],
      branches: [
        for (final b in branches.isEmpty ? [branchOf(const {})] : branches)
          known[b.id]?.copyWith(name: b.name, address: b.address, phone: b.phone, manager: b.manager, open: b.open, openingCash: b.openingCash) ?? b,
      ],
      logins: [for (final u in results[5] as List<Json>) loginOf(u)],
    );
  }

  /// Loads the lists of the active branch.
  Future<void> _loadDesk({required bool owner}) async {
    final id = state.activeBranchId;
    if (id.isEmpty) return;
    final b = apiId(id);
    final now = shopNow();
    final today = apiDate(now);
    final monthStart = DateTime(now.year, now.month);
    final lastMonth = DateTime(now.year, now.month - 1);
    final none = Future.value(const <Json>[]);
    final noMap = Future.value(const <String, dynamic>{});

    final r = await Future.wait<dynamic>([
      _api.all('/staff', {'branch_id': b, 'status': 'all'}), // 0
      _api.all('/bookings', {'branch_id': b, 'from': apiDate(now.subtract(const Duration(days: 7))), 'to': apiDate(now.add(const Duration(days: 14)))}), // 1
      _api.all('/bills', {'branch_id': b, 'from': apiDate(lastMonth), 'to': today}), // 2
      _soft(_api.get('/cash/day', {'branch_id': b, 'date': today}), const <String, dynamic>{}), // 3
      _soft(_api.all('/cash/entries', {'branch_id': b, 'from': apiDate(monthStart), 'to': today}), const <Json>[]), // 4
      owner ? _soft(_api.all('/cash/days', {'branch_id': b, 'from': apiDate(lastMonth), 'to': today}), const <Json>[]) : none, // 5
      _api.all('/stock', {'branch_id': b}), // 6
      _soft(_api.all('/stock/movements', {'branch_id': b, 'from': apiDate(lastMonth), 'to': today}), const <Json>[]), // 7
      _soft(_api.all('/leave', {'branch_id': b}), const <Json>[]), // 8
      _soft(_api.all('/customers', {'branch_id': b}), const <Json>[]), // 9
      _soft(_api.get('/waiting', {'branch_id': b}), const []), // 10
      _soft(_api.get('/attendance', {'branch_id': b, 'from': apiDate(lastMonth), 'to': today}), const <String, dynamic>{}), // 11
      owner ? _soft(_api.get('/salary', {'branch_id': b, 'month': apiMonth(now)}), const <String, dynamic>{}) : noMap, // 12
      owner ? _soft(_api.get('/salary', {'branch_id': b, 'month': apiMonth(lastMonth)}), const <String, dynamic>{}) : noMap, // 13
      owner ? _soft(_api.all('/bookings/overrides', {'branch_id': b, 'from': apiDate(lastMonth), 'to': today}), const <Json>[]) : none, // 14
      owner ? _soft(_api.get('/dashboard/owner', {'branch_id': b}), const <String, dynamic>{}) : noMap, // 15
      _soft(_api.get('/alerts', {'branch_id': owner ? 'all' : b, 'per_page': 100}), const <String, dynamic>{}), // 16
      owner ? _soft(_api.get('/activity', {'per_page': 100}), const <String, dynamic>{}) : noMap, // 17
    ]);
    if (!ref.mounted || state.activeBranchId != id) return; // closed or switched while loading

    List<Json> rowsOf(Object? data, [String key = 'data']) {
      if (data is List) return data.whereType<Json>().toList();
      if (data is Map) return ((data[key] ?? data['data']) as List? ?? const []).whereType<Json>().toList();
      return const [];
    }

    final cashDay = r[3] as Json;
    final attendance = r[11] as Json;
    final edits = <String, AttendanceMark>{
      for (final row in rowsOf(attendance['attendance'] ?? const []))
        attendanceKey(idOf(row['crm_staff_id']), shopTime(row['date']) ?? now): markOf(row['status']),
    };
    final desk = state.desk.copyWith(
      staff: [for (final j in r[0] as List<Json>) staffOf(j)],
      bookings: [for (final j in r[1] as List<Json>) bookingOf(j)],
      bills: [for (final j in r[2] as List<Json>) billOf(j)]..sort((a, b) => b.at.compareTo(a.at)),
      cashEntries: [for (final j in r[4] as List<Json>) cashOf(j)]..sort((a, b) => b.at.compareTo(a.at)),
      pastCloses: [for (final j in r[5] as List<Json>) if (j['actual'] != null && '${j['day_date']}' != today) dayCloseOf(j)],
      products: [for (final j in r[6] as List<Json>) productOf(j)],
      stockMoves: [for (final j in r[7] as List<Json>) moveOf(j)]..sort((a, b) => b.at.compareTo(a.at)),
      leaves: [for (final j in r[8] as List<Json>) leaveOf(j)],
      customers: [for (final j in r[9] as List<Json>) customerOf(j)],
      waiting: [for (final j in rowsOf(r[10])) waitOf(j)],
      attendanceEdits: edits,
      salaries: [
        for (final j in [...rowsOf(r[12], 'rows'), ...rowsOf(r[13], 'rows')]) salaryOf(j),
      ],
      overrides: [for (final j in r[14] as List<Json>) overrideOf(j)],
      openingCash: cashDay['opening'] == null ? null : numOf(cashDay['opening']),
      countedCash: cashDay['actual'] == null ? null : numOf(cashDay['actual']),
      dayClosed: cashDay['status'] == 'closed',
    );
    state = state.copyWith(
      branches: [for (final branch in state.branches) branch.id == id ? desk : branch],
      serverExpectedCash: cashDay['expected'] == null ? null : numOf(cashDay['expected']),
      ownerDash: r[15] as Json,
      notifications: [for (final j in rowsOf(r[16])) alertOf(j)],
      activity: [for (final j in rowsOf(r[17])) activityOf(j)],
    );
  }

  /// A list that may be missing for this login: an error other than 401 gives [fallback].
  Future<dynamic> _soft(Future<dynamic> call, Object fallback) async {
    try {
      return await call;
    } on ApiException catch (e) {
      if (e.unauthorized) rethrow;
      debugPrint('CRM load skipped: ${e.status} ${e.message}');
      return fallback;
    }
  }

  /// Runs a save, then reloads. Returns null, or the message to show.
  Future<String?> _act(Future<dynamic> Function() call, {bool shop = false}) async {
    try {
      await call();
    } on ApiException catch (e) {
      // A shop rule (409) means our copy is old: load it again.
      if (e.status == 409) unawaited(_reload(shop: shop));
      return e.display;
    }
    await _reload(shop: shop);
    return null;
  }

  Future<void> _reload({bool shop = false}) async {
    try {
      if (shop) {
        await refresh();
      } else {
        await _loadDesk(owner: _owner);
      }
    } on ApiException catch (e) {
      debugPrint('CRM reload failed: ${e.message}');
    }
  }

  // ------------------------------------------------------------------ people

  Future<String?> markAttendance(String staffId, AttendanceMark mark) => _act(
    () => _api.post('/attendance/mark', {
      'branch_id': _branch,
      'crm_staff_id': apiId(staffId),
      'date': apiDate(shopNow()),
      'status': markName(mark),
    }),
  );

  Future<String?> editPastAttendance(String staffId, DateTime day, AttendanceMark mark) {
    if (!_owner) return Future.value('Only the owner can edit past attendance.');
    return _act(
      () => _api.post('/attendance/mark', {
        'branch_id': _branch,
        'crm_staff_id': apiId(staffId),
        'date': apiDate(day),
        'status': markName(mark),
      }),
    );
  }

  Future<String?> addLeave({
    required String staffId,
    required LeaveType type,
    required DateTime from,
    required DateTime to,
    required bool halfDay,
    required String reason,
  }) {
    if (reason.trim().isEmpty) return Future.value('Add a reason for the leave.');
    final start = from.isBefore(to) ? from : to;
    final end = to.isAfter(from) ? to : from;
    return _act(
      () => _api.post('/leave', {
        'branch_id': _branch,
        'crm_staff_id': apiId(staffId),
        'type': type.name,
        'start_date': apiDate(start),
        'end_date': apiDate(halfDay ? start : end),
        'half_day': halfDay,
        'reason': reason.trim(),
      }),
    );
  }

  Future<String?> decideLeave(String id, LeaveStatus status, String note) {
    if (status == LeaveStatus.pending) return Future.value('Choose approve or reject.');
    return _act(
      () => _api.post('/leave/${apiId(id)}/decide', {
        'status': status.name,
        if (note.trim().isNotEmpty) 'note': note.trim(),
      }),
    );
  }

  Future<String?> addStaff({
    required String name,
    required String phone,
    required String roleTitle,
    required double salary,
    required String upi,
    required List<String> skills,
  }) {
    if (name.trim().isEmpty || digits(phone).length < 10) return Future.value('Name and phone are required.');
    return _act(
      () => _api.post('/staff', {
        'branch_id': _branch,
        'name': name.trim(),
        'phone': digits(phone),
        'role': roleTitle.trim().isEmpty ? 'Stylist' : roleTitle.trim(),
        'service_ids': _serviceIds(skills),
        'pay_kind': 'monthly',
        if (salary > 0) 'salary': salary,
        if (upi.trim().isNotEmpty) 'upi': upi.trim(),
        'start_hour': 10,
        'end_hour': 19,
      }),
    );
  }

  /// Skills are picked by service name in the app; the API wants service ids.
  List<Object> _serviceIds(List<String> names) => [
    for (final service in state.services)
      if (names.contains(service.name)) apiId(service.id),
  ];

  Future<String?> setStaffActive(String id, bool active) =>
      _act(() => _api.put('/staff/${apiId(id)}', {'status': active ? 'active' : 'inactive'}));

  Future<String?> updateStaffSkills(String id, {required List<String> skills, int? startHour, int? endHour}) => _act(
    () => _api.put('/staff/${apiId(id)}', {
      'service_ids': _serviceIds(skills),
      'start_hour': ?startHour,
      'end_hour': ?endHour,
    }),
  );

  // ------------------------------------------------------------------ money

  Future<String?> addCash({
    required CashKind kind,
    required double amount,
    required String category,
    required String reason,
    String? staffId,
  }) {
    if (amount <= 0) return Future.value('Enter an amount.');
    if (reason.trim().isEmpty) return Future.value('Add a reason.');
    if (kind == CashKind.cashOut && category == 'Staff advance' && staffId == null) {
      return Future.value('Choose who takes the advance.');
    }
    return _act(
      () => _api.post('/cash/entries', {
        'branch_id': _branch,
        'type': kind == CashKind.cashIn ? 'in' : 'out',
        'amount': amount,
        'category': category,
        'reason': reason.trim(),
        if (staffId != null) 'crm_staff_id': apiId(staffId),
      }),
    );
  }

  Future<String?> createBill({
    required String name,
    required String phone,
    required List<BillLine> lines,
    required double discount,
    required Tender tender,
    String? bookingId,
    String? note,
    String? gender,
  }) {
    if (name.trim().isEmpty) return Future.value('Add the customer name.');
    if (digits(phone).length < 10) return Future.value('Enter a 10-digit phone number.');
    if (lines.isEmpty) return Future.value('Add a service or a product.');
    final items = <Map<String, Object?>>[];
    for (final line in lines) {
      if (line.isProduct) {
        items.add({'item_type': 'product', 'ref_id': apiId(line.productId ?? ''), 'qty': line.qty});
        continue;
      }
      final serviceId = line.serviceId ?? state.services.where((s) => s.name == line.name).map((s) => s.id).firstOrNull;
      if (serviceId == null) return Future.value('${line.name} is not on the price list.');
      final staffId = line.staffId ?? state.staff.where((s) => s.name == line.staffName).map((s) => s.id).firstOrNull;
      items.add({
        'item_type': 'service',
        'ref_id': apiId(serviceId),
        'qty': line.qty,
        if (staffId != null) 'crm_staff_id': apiId(staffId),
        // The owner may change the price; reception always gets the list price.
        if (_owner) 'unit_price': line.price,
      });
    }
    return _act(
      () => _api.post('/bills', {
        'branch_id': _branch,
        if (bookingId != null) 'crm_booking_id': apiId(bookingId),
        'customer_name': name.trim(),
        'phone': digits(phone),
        if (gender != null) 'gender': gender.substring(0, 1),
        if (note != null && note.trim().isNotEmpty) 'note': note.trim(),
        'discount': discount,
        'items': items,
        'payments': {'cash': tender.cash, 'upi': tender.upi, 'card': tender.card},
      }),
    );
  }

  Future<String?> voidBill(String id) => _act(() => _api.post('/bills/${apiId(id)}/void'));

  /// Collects a pending due on a bill. The money counts in today's drawer.
  Future<String?> collectDue(String billId, Tender tender) {
    if (tender.total <= 0) return Future.value('Enter the amount collected.');
    return _act(
      () => _api.post('/bills/${apiId(billId)}/payments', {'cash': tender.cash, 'upi': tender.upi, 'card': tender.card}),
    );
  }

  Future<String?> closeDay(double counted) {
    if (counted < 0) return Future.value('Counted cash cannot be negative.');
    return _act(() => _api.post('/cash/day/close', {'branch_id': _branch, 'actual': counted}));
  }

  Future<String?> unlockDay() =>
      _act(() => _api.post('/cash/day/unlock', {'branch_id': _branch, 'day_date': apiDate(shopNow())}));

  Future<String?> createPayroll({
    required String staffId,
    required DateTime month,
    required PayKind kind,
    required double monthly,
    required double dailyRate,
    required double hourlyRate,
    required double hoursWorked,
    required int presentDays,
    required double commissionPercent,
    double advanceRecovery = 0,
  }) => _act(
    () => _api.post('/salary/generate', {
      'branch_id': _branch,
      'month': apiMonth(month),
      'crm_staff_id': apiId(staffId),
      'pay_kind': payKindName(kind),
      'monthly_salary': monthly,
      'daily_rate': dailyRate,
      'hourly_rate': hourlyRate,
      if (kind == PayKind.hourly) 'hours_worked': hoursWorked,
      if (kind == PayKind.daily) 'present_days': presentDays,
      'commission_percent': commissionPercent,
      'advance_recovery': advanceRecovery,
    }),
  );

  Future<String?> addSalaryAdjustment({
    required String salaryId,
    required bool bonus,
    required double amount,
    required String reason,
  }) {
    if (amount <= 0 || reason.trim().isEmpty) return Future.value('Amount and reason are required.');
    return _act(
      () => _api.post('/salary/${apiId(salaryId)}/adjust', {
        'type': bonus ? 'bonus' : 'deduction',
        'amount': amount,
        'reason': reason.trim(),
      }),
    );
  }

  Future<String?> markSalaryPaid({required String salaryId, required String mode, required String reference}) => _act(
    () => _api.post('/salary/${apiId(salaryId)}/paid', {
      'mode': mode,
      if (reference.trim().isNotEmpty) 'reference': reference.trim(),
    }),
  );

  // ------------------------------------------------------------------ bookings

  Future<String?> setBookingStatus(String id, BookingStatus status) =>
      _act(() => _api.put('/bookings/${apiId(id)}/status', {'status': bookingStatusName(status)}));

  /// Asks the server who can take [serviceId] now or next.
  Future<({Availability? result, String? error})> checkAvailability({required String serviceId, String? staffId}) async {
    try {
      final data = await _api.post('/bookings/availability', {
        'branch_id': _branch,
        'crm_service_id': apiId(serviceId),
        if (staffId != null) 'crm_staff_id': apiId(staffId),
      }) as Json;
      return (result: _availabilityOf(data, serviceId), error: null);
    } on ApiException catch (e) {
      return (result: null, error: e.display);
    }
  }

  Availability _availabilityOf(Json data, String serviceId) {
    final service = state.serviceById(serviceId) ?? ServiceOffer(id: serviceId, name: 'Service', price: 0, minutes: 0);
    final requested = data['requested'] is Map ? state.staffById(idOf((data['requested'] as Map)['id'])) : null;
    final options = <SlotSuggestion>[];
    for (final o in (data['options'] as List? ?? const []).whereType<Json>()) {
      final staff = state.staffById(idOf(o['crm_staff_id']));
      if (staff == null) continue;
      options.add(
        SlotSuggestion(
          staff: staff,
          start: shopTime(o['start']) ?? shopNow(),
          now: o['now'] == true,
          label: '${o['label'] ?? ''}',
        ),
      );
    }
    return Availability(
      service: service,
      requested: requested,
      blocked: data['blocked'] == true,
      headline: '${data['headline'] ?? ''}',
      detail: '${data['detail'] ?? ''}',
      options: options,
    );
  }

  Future<BookingResult> addArrivedWalkIn({
    required String serviceId,
    required String staffId,
    String name = 'Walk-in',
    String phone = '',
  }) => _book('/bookings/walk-in', {
    'branch_id': _branch,
    'crm_service_id': apiId(serviceId),
    'crm_staff_id': apiId(staffId),
    'customer_name': name,
    'phone': digits(phone),
  });

  Future<BookingResult> overrideClash({
    required String serviceId,
    required String staffId,
    required String reason,
    String name = 'Walk-in',
    String phone = '',
  }) {
    if (reason.trim().isEmpty) return Future.value((bookingId: null, error: 'Add a reason for the override.'));
    return _book('/bookings/override', {
      'branch_id': _branch,
      'crm_service_id': apiId(serviceId),
      'crm_staff_id': apiId(staffId),
      'customer_name': name,
      'phone': digits(phone),
      'reason': reason.trim(),
    });
  }

  Future<BookingResult> _book(String path, Map<String, Object?> body) async {
    try {
      final data = await _api.post(path, body) as Json;
      final booking = (data['booking'] as Map<String, dynamic>?) ?? data;
      await _reload();
      return (bookingId: idOf(booking['id']), error: null);
    } on ApiException catch (e) {
      return (bookingId: null, error: e.display);
    }
  }

  Future<String?> addWaiting({
    required String name,
    required String phone,
    required String serviceId,
    required String expected,
  }) {
    if (name.trim().isEmpty || digits(phone).length < 10) return Future.value('Name and phone are required.');
    return _act(
      () => _api.post('/waiting', {
        'branch_id': _branch,
        'customer_name': name.trim(),
        'phone': digits(phone),
        'crm_service_id': apiId(serviceId),
        'expected': expected,
      }),
    );
  }

  Future<String?> removeWaiting(String id) => _act(() => _api.delete('/waiting/${apiId(id)}'));

  // ------------------------------------------------------------------ stock

  Future<String?> stockIn({
    required String productId,
    required double qty,
    required String supplier,
    required double purchasePrice,
    required String billNumber,
  }) {
    if (qty <= 0) return Future.value('Enter a quantity.');
    return _act(
      () => _api.post('/stock/in', {
        'branch_id': _branch,
        'crm_stock_item_id': apiId(productId),
        'qty': qty,
        if (purchasePrice > 0) 'cost_price': purchasePrice,
        if (supplier.trim().isNotEmpty) 'supplier': supplier.trim(),
        if (billNumber.trim().isNotEmpty) 'supplier_bill_no': billNumber.trim(),
      }),
    );
  }

  Future<String?> stockOut({
    required String productId,
    required double qty,
    required StockReason reason,
    required String note,
  }) {
    if (qty <= 0) return Future.value('Enter a quantity.');
    return _act(
      () => _api.post('/stock/out', {
        'branch_id': _branch,
        'crm_stock_item_id': apiId(productId),
        'qty': qty,
        'reason': reason.name,
        if (note.trim().isNotEmpty) 'note': note.trim(),
      }),
    );
  }

  Future<String?> correctStock(String productId, double qty, String note) {
    if (qty < 0) return Future.value('Quantity cannot be negative.');
    return _act(
      () => _api.post('/stock/correct', {
        'branch_id': _branch,
        'crm_stock_item_id': apiId(productId),
        'new_qty': qty,
        'note': note.trim().isEmpty ? 'Physical count' : note.trim(),
      }),
    );
  }

  // ------------------------------------------------------------------ settings

  Future<String?> updateShop({String? name, String? address, String? phone}) => _act(
    () => _api.put('/shop', {'name': ?name, 'address': ?address, 'phone': ?phone}),
    shop: true,
  );

  Future<String?> setDiscountLimit(double percent) =>
      _act(() => _api.put('/settings', {'discount_limit_percent': percent}), shop: true);

  Future<String?> setCommission(bool enabled, double percent) => _act(
    () => _api.put('/settings', {'commission_enabled': enabled, 'commission_percent': percent}),
    shop: true,
  );

  Future<String?> setReceptionistEnabled(bool enabled) =>
      _act(() => _api.put('/settings', {'receptionist_enabled': enabled}), shop: true);

  /// Changes the password of the owner or reception login. Changing your own
  /// login ends this session, so the app signs out.
  Future<String?> setPassword({required bool owner, required String password}) async {
    if (password.trim().length < 6) return 'Use at least 6 characters.';
    final role = owner ? UserRole.owner : UserRole.receptionist;
    final self = state.session;
    final login = owner && self != null && self.isOwner
        ? state.logins.where((l) => l.id == self.userId).firstOrNull
        : state.logins.where((l) => l.role == role).firstOrNull;
    if (login == null) return 'No ${owner ? 'owner' : 'reception'} login was found.';
    final error = await _act(() => _api.put('/users/${apiId(login.id)}', {'password': password.trim()}), shop: login.id != self?.userId);
    if (error == null && login.id == self?.userId) await _signedOut();
    return error;
  }

  Future<String?> addCategory(String name) {
    final clean = name.trim();
    if (clean.isEmpty) return Future.value('Name the category.');
    return _act(() => _api.post('/expense-categories', {'name': clean}), shop: true);
  }

  Future<String?> addService({required String name, required double price, required int minutes}) {
    if (name.trim().isEmpty || price <= 0 || minutes <= 0) return Future.value('Name, price and duration are required.');
    return _act(
      () => _api.post('/services', {'name': name.trim(), 'price': price, 'duration_minutes': minutes, 'status': 'active'}),
      shop: true,
    );
  }

  Future<String?> updateService(String id, {required double price, required int minutes}) {
    if (price <= 0 || minutes <= 0) return Future.value('Price and duration are required.');
    return _act(() => _api.put('/services/${apiId(id)}', {'price': price, 'duration_minutes': minutes}), shop: true);
  }

  // ------------------------------------------------------------------ branches

  Future<String?> switchBranch(String id) async {
    final matches = state.branches.where((branch) => branch.id == id);
    if (matches.isEmpty) return 'That branch is not on this shop.';
    final branch = matches.first;
    if (!branch.open && !_owner) return '${branch.name} is paused. Ask the owner to open it.';
    if (id == state.activeBranchId) return null;
    final previous = state.activeBranchId;
    state = state.copyWith(activeBranchId: id);
    try {
      await _loadDesk(owner: _owner);
      (await _prefs())?.setString(_branchKey, id);
      return null;
    } on ApiException catch (e) {
      state = state.copyWith(activeBranchId: previous);
      return e.display;
    }
  }

  Future<String?> addBranch({
    required String name,
    required String address,
    required String phone,
    required String manager,
    double openingCash = 0,
  }) async {
    if (name.trim().isEmpty) return 'Name the branch.';
    try {
      final data = await _api.post('/branches', {
        'name': name.trim(),
        'address': address.trim(),
        'phone': phone.trim(),
        'manager': manager.trim().isEmpty ? 'Owner' : manager.trim(),
        'opening_cash': openingCash,
      }) as Json;
      await _reload(shop: true);
      return await switchBranch(idOf(data['id']));
    } on ApiException catch (e) {
      return e.display;
    }
  }

  Future<String?> updateBranch({
    required String id,
    required String name,
    required String address,
    required String phone,
    required String manager,
    double? openingCash,
  }) {
    if (name.trim().isEmpty) return Future.value('Name the branch.');
    return _act(
      () => _api.put('/branches/${apiId(id)}', {
        'name': name.trim(),
        'address': address.trim(),
        'phone': phone.trim(),
        'manager': manager.trim().isEmpty ? 'Owner' : manager.trim(),
        'opening_cash': ?openingCash,
      }),
      shop: true,
    );
  }

  Future<String?> setBranchOpen(String id, bool open) =>
      _act(() => _api.post('/branches/${apiId(id)}/toggle', {'status': open ? 'open' : 'paused'}), shop: true);

  // ------------------------------------------------------------------ alerts

  Future<void> markNotificationRead(String id) async {
    _markRead((note) => note.id == id);
    try {
      await _api.post('/alerts/${apiId(id)}/read');
    } on ApiException catch (e) {
      debugPrint('Alert read failed: ${e.message}');
    }
  }

  Future<void> markAllNotificationsRead() async {
    _markRead((_) => true);
    try {
      await _api.post('/alerts/read-all');
    } on ApiException catch (e) {
      debugPrint('Alerts read failed: ${e.message}');
    }
  }

  void _markRead(bool Function(ShopNotification) test) {
    state = state.copyWith(
      notifications: [
        for (final note in state.notifications)
          if (test(note)) note.copyWith(read: true) else note,
      ],
    );
  }
}
