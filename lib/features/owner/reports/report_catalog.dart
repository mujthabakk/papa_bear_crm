import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:papa_bear_crm/core/format/pb_format.dart';
import 'package:papa_bear_crm/data/api/api_client.dart';
import 'package:papa_bear_crm/data/crm/crm_controller.dart';

class ReportDef {
  const ReportDef({required this.id, required this.group, required this.title, required this.blurb});

  final String id;
  final String group;
  final String title;
  final String blurb;
}

class ReportRow {
  const ReportRow(this.title, this.value, [this.meta = '', this.href]);

  final String title;
  final String value;
  final String meta;
  final String? href;
}

const reportCatalog = <ReportDef>[
  ReportDef(id: 'daily-sales', group: 'Sales', title: 'Daily sales', blurb: 'Bills, discount and payment split for today.'),
  ReportDef(id: 'monthly-sales', group: 'Sales', title: 'Monthly sales', blurb: 'Day by day for this month.'),
  ReportDef(id: 'service-sales', group: 'Sales', title: 'Service-wise sales', blurb: 'How often each service was done.'),
  ReportDef(id: 'product-sales', group: 'Sales', title: 'Product sales', blurb: 'Retail products sold from bills.'),
  ReportDef(id: 'staff-sales', group: 'Sales', title: 'Staff-wise sales', blurb: 'Services and amount per stylist.'),
  ReportDef(id: 'payment-mode', group: 'Sales', title: 'Payment mode', blurb: 'Cash, UPI and card collections.'),
  ReportDef(id: 'discounts', group: 'Sales', title: 'Discount report', blurb: 'Every discount on a saved bill.'),
  ReportDef(id: 'pending-dues', group: 'Sales', title: 'Pending dues', blurb: 'Part-paid bills and the balance.'),
  ReportDef(id: 'today-bookings', group: 'Bookings', title: "Today's bookings", blurb: 'Online and walk-in with status.'),
  ReportDef(id: 'online-vs-walkin', group: 'Bookings', title: 'Online vs walk-in', blurb: 'Count and sales from each source.'),
  ReportDef(id: 'noshow', group: 'Bookings', title: 'No-show and cancellation', blurb: 'Online bookings that did not happen.'),
  ReportDef(id: 'clash', group: 'Bookings', title: 'Clash overrides', blurb: 'Walk-ins the owner forced into a booked time.'),
  ReportDef(id: 'utilisation', group: 'Bookings', title: 'Staff utilisation', blurb: 'Booked minutes against the working day.'),
  ReportDef(id: 'cashbook', group: 'Cash', title: 'Cash in and cash out', blurb: 'Every drawer entry with who entered it.'),
  ReportDef(id: 'day-close', group: 'Cash', title: 'Day close', blurb: 'Expected cash against the count.'),
  ReportDef(id: 'cash-diff', group: 'Cash', title: 'Cash difference', blurb: 'Days where the count did not match.'),
  ReportDef(id: 'expenses', group: 'Cash', title: 'Expenses', blurb: 'Cash out grouped by category.'),
  ReportDef(id: 'profit', group: 'Cash', title: 'Simple profit', blurb: 'Sales minus expenses, stock and salaries.'),
  ReportDef(id: 'current-stock', group: 'Inventory', title: 'Current stock', blurb: 'Quantity and stock value.'),
  ReportDef(id: 'stock-in', group: 'Inventory', title: 'Stock in', blurb: 'Purchases with supplier and bill number.'),
  ReportDef(id: 'stock-out', group: 'Inventory', title: 'Stock out', blurb: 'Sold, used, damaged or expired.'),
  ReportDef(id: 'damaged', group: 'Inventory', title: 'Damaged and expired', blurb: 'Write-offs and their value.'),
  ReportDef(id: 'low-stock', group: 'Inventory', title: 'Low stock', blurb: 'Products under the minimum.'),
  ReportDef(id: 'stock-ledger', group: 'Inventory', title: 'Stock history', blurb: 'In and out with a running note.'),
  ReportDef(id: 'suppliers', group: 'Inventory', title: 'Supplier purchases', blurb: 'What was bought from each supplier.'),
  ReportDef(id: 'daily-attendance', group: 'People', title: 'Daily attendance', blurb: 'Who is in, out, late or on leave.'),
  ReportDef(id: 'monthly-attendance', group: 'People', title: 'Monthly attendance', blurb: 'Present, half day and leave on the salary run.'),
  ReportDef(id: 'late-ot', group: 'People', title: 'Late and overtime', blurb: 'Late days and extra hours.'),
  ReportDef(id: 'leave-report', group: 'People', title: 'Leave report', blurb: 'Requested, approved and rejected.'),
  ReportDef(id: 'salary-register', group: 'People', title: 'Salary register', blurb: 'Net pay and paid status for the month.'),
  ReportDef(id: 'advances', group: 'People', title: 'Advance report', blurb: 'Advance still to recover.'),
  ReportDef(id: 'commission', group: 'People', title: 'Commission', blurb: 'Service commission on the current slips.'),
  ReportDef(id: 'payslips', group: 'People', title: 'Payslips', blurb: 'Open a row from Salary for the full slip.'),
  ReportDef(id: 'customers', group: 'Customers', title: 'Customer list', blurb: 'Phone, visits and spend.'),
  ReportDef(id: 'new-repeat', group: 'Customers', title: 'New vs repeat', blurb: 'First visit this month against returning customers.'),
  ReportDef(id: 'visits', group: 'Customers', title: 'Visit history', blurb: 'Recent bills by customer.'),
  ReportDef(id: 'activity', group: 'Control', title: 'Activity log', blurb: 'Who created or changed shop records.'),
];


/// Rows of one report from `GET /reports/{key}` for the active branch.
final reportProvider = FutureProvider.autoDispose.family<List<ReportRow>, String>((ref, key) async {
  final api = ref.read(apiClientProvider);
  final branch = ref.watch(crmProvider.select((state) => state.activeBranchId));
  final data = await api.get('/reports/$key', {'branch_id': apiId(branch)}) as Map<String, dynamic>;
  final rows = [
    for (final row in (data['rows'] as List? ?? const []).whereType<Map<String, dynamic>>()) reportRowOf(row),
  ];
  final total = data['total'];
  if (total is Map<String, dynamic> && total['label'] != null) {
    rows.add(ReportRow('${total['label']}', _valueText(total)));
  }
  if (rows.isEmpty) rows.add(const ReportRow('Nothing to show for this period', '—'));
  return rows;
});

ReportRow reportRowOf(Map<String, dynamic> row) {
  final meta = '${row['meta'] ?? ''}';
  return ReportRow('${row['title'] ?? ''}', _valueText(row), meta, _href(row['link'], meta));
}

String _valueText(Map<String, dynamic> row) {
  final text = row['value_text'];
  if (text != null && '$text'.isNotEmpty) return '$text';
  final value = row['value'];
  return value is num ? inr(value) : '${value ?? '—'}';
}

/// Maps the API link to the inner screen the app opens.
String? _href(Object? link, String meta) {
  if (link is! Map) return null;
  final id = link['id'];
  final base = switch ('${link['type']}') {
    'staff' => '/staff',
    'stock' => '/stock',
    'bill' => '/bills',
    'booking' => '/bookings',
    'leave' => '/leave',
    'salary' => '/salary',
    'customer' => '/customers',
    'profit' => '/profit',
    _ => null,
  };
  if (base == null) return null;
  if (base == '/profit') return const {'sales', 'expenses', 'stock', 'salaries', 'result'}.contains(meta) ? '/profit/$meta' : '/profit';
  return id == null ? null : '$base/$id';
}
