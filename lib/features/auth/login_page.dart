import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:papa_bear_crm/core/theme/pb_colors.dart';
import 'package:papa_bear_crm/core/theme/pb_theme.dart';
import 'package:papa_bear_crm/core/widgets/bear_mark.dart';
import 'package:papa_bear_crm/core/widgets/pb_controls.dart';
import 'package:papa_bear_crm/core/widgets/pb_toast.dart';
import 'package:papa_bear_crm/data/crm/crm_controller.dart';

class LoginPage extends ConsumerStatefulWidget {
  const LoginPage({super.key});

  @override
  ConsumerState<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends ConsumerState<LoginPage> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _enter() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final error = await ref.read(crmProvider.notifier).login(_email.text, _password.text);
    if (!mounted) return;
    setState(() {
      _busy = false;
      _error = error;
    });
    if (error != null) showPbToast(context, error);
  }

  @override
  Widget build(BuildContext context) {
    final boot = ref.watch(crmBootProvider);
    final wide = MediaQuery.sizeOf(context).width >= 960;

    final brand = Container(
      color: PbColors.ink,
      padding: EdgeInsets.all(wide ? 48 : 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const BearMark(size: 52, onDark: true),
          const SizedBox(height: 22),
          Text('PapaBear', style: PbText.display(wide ? 64 : 46, color: PbColors.cream, weight: 560)),
          Text('Shop CRM', style: PbText.display(wide ? 36 : 28, color: PbColors.honey, weight: 500)),
          const SizedBox(height: 16),
          Text(
            'Reception runs one branch at the counter. The owner manages all of them.',
            style: PbText.body(16, color: const Color(0xFFE7D8C6)),
          ),
        ],
      ),
    );

    final form = ColoredBox(
      color: PbColors.cream,
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(28),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 440),
            child: boot.isLoading || _busy
                ? Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const CircularProgressIndicator(),
                      const SizedBox(height: 16),
                      Text(_busy ? 'Opening the shop…' : 'Checking your login…', style: PbText.body(15, color: PbColors.inkSoft)),
                    ],
                  )
                : AutofillGroup(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('SIGN IN', style: PbText.body(11, weight: FontWeight.w600, color: PbColors.honeyDeep, letterSpacing: 1.4)),
                        const SizedBox(height: 8),
                        Text('Welcome back', style: PbText.display(34)),
                        const SizedBox(height: 6),
                        Text(
                          'Use the email and password the shop owner gave you. The app opens the counter or the office for your login.',
                          style: PbText.body(14, color: PbColors.inkSoft),
                        ),
                        const SizedBox(height: 18),
                        PbField(label: 'Email', controller: _email, hint: 'name@shop.com', keyboard: TextInputType.emailAddress),
                        const SizedBox(height: 12),
                        PbField(label: 'Password', controller: _password, hint: 'Your password', obscure: true, onSubmitted: (_) => _enter()),
                        if (_error != null) ...[
                          const SizedBox(height: 8),
                          Text(_error!, style: PbText.body(13, color: PbColors.clay)),
                        ],
                        const SizedBox(height: 16),
                        PbButton(label: 'Sign in', expand: true, onPressed: _enter),
                      ],
                    ),
                  ),
          ),
        ),
      ),
    );

    if (!wide) {
      return ColoredBox(
        color: PbColors.cream,
        child: SafeArea(
          child: Column(
            children: [
              brand,
              Expanded(child: form),
            ],
          ),
        ),
      );
    }

    return Row(
      children: [
        Expanded(flex: 6, child: brand),
        Expanded(flex: 5, child: form),
      ],
    );
  }
}
