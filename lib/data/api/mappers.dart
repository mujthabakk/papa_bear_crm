import 'package:papa_bear_crm/core/format/pb_format.dart';
import 'package:papa_bear_crm/data/api/api_client.dart';
import 'package:papa_bear_crm/data/models/models.dart';

typedef Json = Map<String, dynamic>;

Json _map(Object? value) => value is Map<String, dynamic> ? value : const {};
List<Json> _list(Object? value) => value is List ? value.whereType<Map<String, dynamic>>().toList() : const [];
String _text(Object? value, [String fallback = '']) => value == null ? fallback : '$value';

// ---------------------------------------------------------------- enum names
// API names differ from the app enums (see section 2 of the backend guide).

BookingStatus bookingStatusOf(Object? v) => switch ('$v') {
  'arrived' => BookingStatus.arrived,
  'done' => BookingStatus.completed,
  'no_show' => BookingStatus.noShow,
  'cancelled' => BookingStatus.cancelled,
  _ => BookingStatus.upcoming,
};

String bookingStatusName(BookingStatus s) => switch (s) {
  BookingStatus.upcoming => 'booked',
  BookingStatus.arrived => 'arrived',
  BookingStatus.completed => 'done',
  BookingStatus.noShow => 'no_show',
  BookingStatus.cancelled => 'cancelled',
};

BookingSource sourceOf(Object? v) => '$v' == 'walkin' ? BookingSource.walkIn : BookingSource.online;

AttendanceMark markOf(Object? v) => switch ('$v') {
  'present' => AttendanceMark.present,
  'absent' => AttendanceMark.absent,
  'half' || 'half_day' => AttendanceMark.halfDay,
  'leave' => AttendanceMark.leave,
  'weekly_off' => AttendanceMark.weeklyOff,
  _ => AttendanceMark.unmarked,
};

String markName(AttendanceMark m) => switch (m) {
  AttendanceMark.present => 'present',
  AttendanceMark.absent => 'absent',
  AttendanceMark.halfDay => 'half',
  AttendanceMark.leave => 'leave',
  AttendanceMark.weeklyOff => 'weekly_off',
  AttendanceMark.unmarked => 'unmarked',
};

LeaveType leaveTypeOf(Object? v) => switch ('$v') {
  'sick' => LeaveType.sick,
  'unpaid' => LeaveType.unpaid,
  _ => LeaveType.casual,
};

LeaveStatus leaveStatusOf(Object? v) => switch ('$v') {
  'approved' => LeaveStatus.approved,
  'rejected' => LeaveStatus.rejected,
  _ => LeaveStatus.pending,
};

StockReason stockReasonOf(Object? reason, Object? type) => switch ('${reason ?? type}') {
  'sold' || 'sale' => StockReason.sold,
  'used' || 'usage' || 'out' => StockReason.used,
  'damaged' => StockReason.damaged,
  'expired' => StockReason.expired,
  'correction' || 'correct' => StockReason.correction,
  _ => StockReason.purchase,
};

PayKind payKindOf(Object? v) => switch ('$v') {
  'daily' => PayKind.daily,
  'hourly' => PayKind.hourly,
  'salary_plus_commission' => PayKind.salaryPlusCommission,
  'commission_only' => PayKind.commissionOnly,
  _ => PayKind.monthly,
};

String payKindName(PayKind k) => switch (k) {
  PayKind.monthly => 'monthly',
  PayKind.daily => 'daily',
  PayKind.hourly => 'hourly',
  PayKind.salaryPlusCommission => 'salary_plus_commission',
  PayKind.commissionOnly => 'commission_only',
};

UserRole roleOf(Json user) {
  final role = _text(user['role'], _text(_map(user['user_type'])['slug']));
  return role == 'receptionist' ? UserRole.receptionist : UserRole.owner;
}

DateTime _day(Object? v) => shopTime(v) ?? shopNow();

// ---------------------------------------------------------------- records

Session sessionOf(Json user) => Session(
  role: roleOf(user),
  displayName: _text(user['name'], 'CRM user'),
  userId: idOf(user['id']),
  email: _text(user['email']),
  branchId: idOf(user['crm_branch_id'] ?? _map(user['branch'])['id']),
);

CrmLogin loginOf(Json j) => CrmLogin(
  id: idOf(j['id']),
  name: _text(j['name']),
  email: _text(j['email']),
  role: roleOf(j),
  active: j['status'] == true || j['status'] == 1 || j['status'] == 'active',
  branchId: idOf(j['crm_branch_id']),
);

ShopSettings settingsOf(Json shop, Json rules, List<String> categories) => ShopSettings(
  name: _text(shop['name'], 'Shop'),
  address: _text(shop['address'] ?? rules['address'], _text(shop['city'])),
  phone: _text(shop['phone']),
  discountLimitPercent: numOf(rules['discount_limit_percent']),
  receptionistEnabled: rules['receptionist_enabled'] != false,
  commissionEnabled: rules['commission_enabled'] == true,
  commissionPercent: numOf(rules['commission_percent']),
  overtimeRate: numOf(rules['overtime_rate']),
  paidLeavePerYear: intOf(rules['paid_leave_per_year']),
  workingDays: intOf(rules['working_days']),
  weeklyOff: _text(rules['weekly_off'], 'Monday'),
  expenseCategories: categories,
  ownerPassword: '',
  receptionistPassword: '',
);

ServiceOffer serviceOf(Json j) => ServiceOffer(
  id: idOf(j['id']),
  name: _text(j['name']),
  price: numOf(j['price']),
  minutes: intOf(j['duration_minutes']),
);

StaffMember staffOf(Json j) {
  final today = _map(j['today']);
  final now = shopNow();
  final skills = _list(j['skills']).map((s) => _text(s['name'])).where((n) => n.isNotEmpty).toList();
  return StaffMember(
    id: idOf(j['id']),
    name: _text(j['name']),
    code: _text(j['code']),
    roleTitle: _text(j['role'], 'Stylist'),
    phone: _text(j['phone']),
    joining: _day(j['joining_date']),
    monthlySalary: numOf(j['salary']),
    upiMasked: _text(j['upi'], 'UPI not set'),
    skills: skills,
    startHour: j['start_hour'] == null ? 10 : intOf(j['start_hour']),
    endHour: j['end_hour'] == null ? 19 : intOf(j['end_hour']),
    active: _text(j['status'], 'active') == 'active',
    today: markOf(today['status']),
    advanceBalance: numOf(j['advance_balance']),
    checkIn: timeOn(now, today['in_time']),
    checkOut: timeOn(now, today['out_time']),
    late: today['late'] == true,
    overtimeHours: numOf(today['overtime_hours']),
    payKind: payKindOf(j['pay_kind']),
    dailyRate: numOf(j['daily_rate']),
    hourlyRate: numOf(j['hourly_rate']),
    commissionPercent: numOf(j['commission_percent']),
  );
}

Booking bookingOf(Json j) => Booking(
  id: idOf(j['id']),
  customerName: _text(j['customer_name'], 'Walk-in'),
  phone: _text(j['phone']),
  serviceId: idOf(j['crm_service_id'] ?? _map(j['service'])['id']),
  serviceName: _text(_map(j['service'])['name']),
  minutes: intOf(j['duration_minutes']),
  staffId: idOf(j['crm_staff_id'] ?? _map(j['staff'])['id']),
  start: _day(j['scheduled_at']),
  status: bookingStatusOf(j['status']),
  source: sourceOf(j['source']),
);

Bill billOf(Json j) {
  final pay = _map(j['payments']);
  final lines = [
    for (final item in _list(j['items']))
      BillLine(
        name: _text(item['name']),
        qty: intOf(item['qty']) == 0 ? 1 : intOf(item['qty']),
        price: numOf(item['unit_price']),
        staffName: _text(_map(item['staff'])['name'], item['item_type'] == 'product' ? 'Counter' : 'Unassigned'),
        isProduct: item['item_type'] == 'product',
        productId: item['item_type'] == 'product' ? idOf(item['ref_id']) : null,
        serviceId: item['item_type'] == 'service' ? idOf(item['ref_id']) : null,
        staffId: item['crm_staff_id'] == null ? null : idOf(item['crm_staff_id']),
      ),
  ];
  final paid = numOf(j['paid']);
  final tender = pay.isEmpty
      ? Tender(
          cash: j['pay_mode'] == 'cash' ? paid : 0,
          upi: j['pay_mode'] == 'upi' ? paid : 0,
          card: j['pay_mode'] == 'card' ? paid : 0,
        )
      : Tender(cash: numOf(pay['cash']), upi: numOf(pay['upi']), card: numOf(pay['card']));
  return Bill(
    id: idOf(j['id']),
    number: _text(j['bill_no']),
    at: _day(j['billed_at'] ?? j['created_at']),
    customerName: _text(j['customer_name'], 'Customer'),
    phone: _text(j['phone']),
    source: sourceOf(j['source']),
    lines: lines,
    discount: numOf(j['discount']),
    tender: tender,
    note: j['note'] as String?,
    voided: j['status'] == 'void',
    serverTotal: j['total'] == null ? null : numOf(j['total']),
    serverBalance: j['balance'] == null ? null : numOf(j['balance']),
  );
}

CashEntry cashOf(Json j) => CashEntry(
  id: idOf(j['id']),
  kind: j['type'] == 'in' ? CashKind.cashIn : CashKind.cashOut,
  amount: numOf(j['amount']),
  reason: _text(j['reason'] ?? j['note'], _text(j['category'])),
  category: _text(j['category'], 'Others'),
  at: shopTime(j['created_at']) ?? _day(j['entry_date']),
  actor: _text(j['actor_name'], 'Desk'),
  fromBill: j['crm_salary_row_id'] != null,
);

ProductItem productOf(Json j) => ProductItem(
  id: idOf(j['id']),
  name: _text(j['name']),
  brand: _text(j['brand']),
  category: _text(j['category']),
  unit: _text(j['unit'], 'pcs'),
  purchasePrice: numOf(j['cost_price']),
  sellingPrice: numOf(j['sell_price']),
  qty: numOf(j['qty']),
  minimum: numOf(j['reorder_level']),
  use: j['kind'] == 'in_shop' ? ProductUse.inShop : ProductUse.retail,
  supplier: _text(j['supplier']),
);

StockMove moveOf(Json j) {
  final reason = stockReasonOf(j['reason'], j['type']);
  final raw = numOf(j['qty']);
  final qty = switch (reason) {
    StockReason.purchase => raw.abs(),
    StockReason.correction => raw,
    _ => -raw.abs(),
  };
  return StockMove(
    id: idOf(j['id']),
    productId: idOf(j['crm_stock_item_id']),
    reason: reason,
    qty: qty,
    at: _day(j['created_at']),
    actor: _text(j['actor'] ?? j['actor_name'], 'Desk'),
    note: _text(j['note'], reason.label),
    supplier: j['supplier'] as String?,
    billNumber: (j['supplier_bill_no'] ?? j['reference']) as String?,
  );
}

LeaveRequest leaveOf(Json j) => LeaveRequest(
  id: idOf(j['id']),
  staffId: idOf(j['crm_staff_id'] ?? _map(j['staff'])['id']),
  type: leaveTypeOf(j['type']),
  from: _day(j['start_date']),
  to: _day(j['end_date'] ?? j['start_date']),
  halfDay: j['half_day'] == true,
  reason: _text(j['reason']),
  status: leaveStatusOf(j['status']),
  decisionNote: j['decision_note'] as String?,
);

Customer customerOf(Json j) => Customer(
  id: idOf(j['id']),
  name: _text(j['name']),
  phone: _text(j['phone']),
  visits: intOf(j['visits']),
  spend: numOf(j['spend']),
  gender: switch ('${j['gender']}'.toUpperCase()) {
    'F' || 'FEMALE' => 'Female',
    'M' || 'MALE' => 'Male',
    'O' || 'OTHER' => 'Other',
    _ => null,
  },
  notes: j['notes'] as String?,
  firstVisit: shopTime(j['first_visit']),
  lastVisit: shopTime(j['last_visit']),
);

WaitEntry waitOf(Json j) => WaitEntry(
  id: idOf(j['id']),
  name: _text(j['customer_name']),
  phone: _text(j['phone']),
  serviceId: idOf(j['crm_service_id']),
  serviceName: _text(j['service']),
  minutes: intOf(j['duration_minutes']),
  at: _day(j['added_at']),
  expected: _text(j['expected']),
);

ActivityEntry activityOf(Json j) => ActivityEntry(
  id: idOf(j['id']),
  at: _day(j['created_at']),
  actor: _text(j['actor_name'], 'System'),
  roleLabel: _text(j['role']),
  action: _text(j['message'], _text(j['action'])),
  branchName: _text(j['branch_name']),
);

ShopNotification alertOf(Json j) => ShopNotification(
  id: idOf(j['id']),
  branchId: idOf(j['branch_id']),
  branchName: _text(j['branch_name']),
  title: _text(j['title']),
  body: _text(j['body']),
  at: _day(j['created_at']),
  read: j['is_read'] == true,
  // The server already sends only the alerts meant for this login.
  forOwner: true,
  forDesk: true,
);

DayCloseSnapshot dayCloseOf(Json j) => DayCloseSnapshot(
  at: _day(j['day_date'] ?? j['date']),
  expected: numOf(j['expected']),
  counted: numOf(j['actual']),
);

ClashOverride overrideOf(Json j) => ClashOverride(
  id: idOf(j['id']),
  at: _day(j['created_at']),
  staffName: _text(j['staff']),
  customerName: _text(j['customer_name']),
  reason: _text(j['reason']),
  actor: _text(j['actor']),
  serviceName: _text(j['service']),
);

SalaryDraft salaryOf(Json j) {
  final month = DateTime.tryParse('${_text(j['month'])}-01') ?? DateTime(shopNow().year, shopNow().month);
  final server = <String, double>{
    for (final key in ['per_day', 'base', 'unpaid_deduction', 'ot', 'gross', 'deductions', 'net'])
      if (j[key] != null) key: numOf(j[key]),
  };
  return SalaryDraft(
    id: idOf(j['id']),
    staffId: idOf(j['crm_staff_id'] ?? _map(j['staff'])['id']),
    month: DateTime(month.year, month.month),
    workingDays: intOf(j['working_days']),
    present: intOf(j['present']),
    halfDays: intOf(j['half_days']),
    paidLeave: intOf(j['paid_leave']),
    unpaidLeave: intOf(j['unpaid_leave']),
    lateDays: intOf(j['late_days']),
    overtimeHours: numOf(j['overtime_hours']),
    overtimeRate: numOf(j['overtime_rate']),
    monthlySalary: numOf(j['monthly_salary']),
    commission: numOf(j['commission']),
    bonus: numOf(j['bonus']),
    advanceRecovery: numOf(j['advance_recovery']),
    status: j['status'] == 'paid' ? SalaryStatus.paid : SalaryStatus.unpaid,
    payKind: payKindOf(j['pay_kind']),
    dailyRate: numOf(j['daily_rate']),
    hourlyRate: numOf(j['hourly_rate']),
    hoursWorked: numOf(j['hours_worked']),
    commissionPercent: numOf(j['commission_percent']),
    bonusReason: j['bonus_reason'] as String?,
    otherDeduction: numOf(j['other_deduction']),
    deductionReason: j['deduction_reason'] as String?,
    paidMode: j['paid_mode'] as String?,
    paidOn: shopTime(j['paid_on']),
    reference: j['reference'] as String?,
    server: server,
  );
}

/// A branch without its lists; the active branch is filled by the controller.
BranchDesk branchOf(Json j) => BranchDesk(
  id: idOf(j['id']),
  name: _text(j['name']),
  address: _text(j['address']),
  phone: _text(j['phone']),
  manager: _text(j['manager'], 'Owner'),
  open: _text(j['status'], 'open') != 'paused' && j['is_active'] != false,
  staff: const [],
  bookings: const [],
  bills: const [],
  cashEntries: const [],
  products: const [],
  stockMoves: const [],
  leaves: const [],
  customers: const [],
  waiting: const [],
  salaries: const [],
  overrides: const [],
  attendanceEdits: const {},
  openingCash: numOf(j['opening_cash']),
  countedCash: null,
  dayClosed: false,
  billSequence: intOf(j['bill_sequence']),
);
