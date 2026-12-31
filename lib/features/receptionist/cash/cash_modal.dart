import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:papa_bear_crm/core/theme/pb_colors.dart';
import 'package:papa_bear_crm/core/theme/pb_theme.dart';
import 'package:papa_bear_crm/core/widgets/pb_controls.dart';
import 'package:papa_bear_crm/core/widgets/pb_modal.dart';
import 'package:papa_bear_crm/core/widgets/pb_toast.dart';
import 'package:papa_bear_crm/data/crm/crm_controller.dart';

void showCashModal(BuildContext context, CashKind kind) {
  showPbModal<void>(
    context: context,
    kicker: kind.label,
    title: kind == CashKind.cashIn ? 'Money coming in' : 'Money leaving the drawer',
    subtitle: kind == CashKind.cashOut
        ? 'Tea, cleaning, supplier payment, staff advance or owner withdrawal.'
        : 'Other cash received, besides customer bills.',
    child: CashForm(kind: kind),
  );
}

class CashForm extends ConsumerStatefulWidget {
  const CashForm({super.key, required this.kind});

  final CashKind kind;

  @override
  ConsumerState<CashForm> createState() => _CashFormState();
}

class _CashFormState extends ConsumerState<CashForm> {
  final _amount = TextEditingController();
  final _reason = TextEditingController();
  String? _category;
  String? _staffId;
  bool _saving = false;

  @override
  void dispose() {
    _amount.dispose();
    _reason.dispose();
    super.dispose();
  }

  /// Salary is paid from the salary page, which adds its own cash out.
  List<String> _categories(List<String> all) => all.where((c) => c != 'Salary').toList();

  Future<void> _save() async {
    if (_saving) return;
    final categories = _categories(ref.read(crmProvider).shop.expenseCategories);
    setState(() => _saving = true);
    final error = await (ref.read(crmProvider.notifier).addCash(
      kind: widget.kind,
      amount: double.tryParse(_amount.text) ?? 0,
      category: _category ?? (widget.kind == CashKind.cashIn || categories.isEmpty ? 'Others' : categories.first),
      reason: _reason.text,
      staffId: _category == 'Staff advance' ? _staffId : null,
    ));
    if (!mounted) return;
    setState(() => _saving = false);
    if (error != null) {
      showPbToast(context, error);
      return;
    }
    showPbToast(context, '${widget.kind.label} saved');
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final categories = _categories(ref.watch(crmProvider.select((state) => state.shop.expenseCategories)));
    final staff = ref.watch(crmProvider.select((state) => state.activeStaff));
    return FormBody(
      footer: ModalFooter(
        children: [
          PbButton(label: 'Cancel', primary: false, onPressed: () => Navigator.pop(context)),
          PbButton(label: _saving ? 'Saving…' : 'Save entry', onPressed: _saving ? null : _save),
        ],
      ),
      children: [
        PbField(label: 'Amount', controller: _amount, number: true, hint: '0'),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final category in categories)
              PbChoice(label: category, selected: _category == category, onTap: () => setState(() => _category = category)),
          ],
        ),
        if (widget.kind == CashKind.cashOut && _category == 'Staff advance') ...[
          const SizedBox(height: 12),
          Text('Who takes the advance', style: PbText.body(12.5, weight: FontWeight.w600, color: PbColors.inkSoft)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final member in staff)
                PbChoice(label: member.name, selected: _staffId == member.id, onTap: () => setState(() => _staffId = member.id)),
            ],
          ),
        ],
        const SizedBox(height: 12),
        PbField(label: 'Reason', controller: _reason, hint: 'What is this for?', maxLines: 2),
      ],
    );
  }
}
