import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';

class ChangePasswordScreen extends StatefulWidget {
  const ChangePasswordScreen({super.key});

  @override
  State<ChangePasswordScreen> createState() => _ChangePasswordScreenState();
}

class _ChangePasswordScreenState extends State<ChangePasswordScreen> {
  final _current = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();

  bool _obscureCurrent = true;
  bool _obscure = true;
  bool _obscure2 = true;

  String? _currentErr, _passErr, _confirmErr;

  @override
  void dispose() {
    _current.dispose();
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  int get _strength {
    final p = _password.text;
    if (p.isEmpty) return 0;
    var s = 0;
    if (p.length >= 8) s++;
    if (RegExp(r'[A-Z]').hasMatch(p)) s++;
    if (RegExp(r'[0-9]').hasMatch(p)) s++;
    if (RegExp(r'[!@#\$%^&*(),.?":{}|<>]').hasMatch(p)) s++;
    if (s <= 1) return 1;
    if (s == 2) return 2;
    return 3;
  }

  String get _strengthLabel => ['', 'Weak', 'Medium', 'Strong'][_strength];

  Color get _strengthColor => [
        Colors.transparent,
        AppColors.error,
        Colors.orange,
        AppColors.teal,
      ][_strength];

  bool get _isValid =>
      _current.text.isNotEmpty &&
      _password.text.length >= 8 &&
      _confirm.text == _password.text;

  void _validateAll() {
    setState(() {
      _currentErr =
          _current.text.isEmpty ? 'Current password is required' : null;
      _passErr = _password.text.isEmpty
          ? 'Password is required'
          : _password.text.length < 8
              ? 'At least 8 characters'
              : null;
      _confirmErr = _confirm.text.isEmpty
          ? 'Confirm your password'
          : _confirm.text != _password.text
              ? 'Passwords do not match'
              : null;
    });
  }

  void _validateField(String field) {
    setState(() {
      switch (field) {
        case 'current':
          _currentErr = null;
        case 'password':
          _passErr = _password.text.isEmpty
              ? null
              : _password.text.length < 8
                  ? 'At least 8 characters'
                  : null;
          if (_confirm.text.isNotEmpty) {
            _confirmErr = _confirm.text != _password.text
                ? 'Passwords do not match'
                : null;
          }
        case 'confirm':
          _confirmErr = _confirm.text.isEmpty
              ? null
              : _confirm.text != _password.text
                  ? 'Passwords do not match'
                  : null;
      }
    });
  }

  Future<void> _submit() async {
    _validateAll();
    if (!_isValid) return;
    final ok = await context.read<AuthProvider>().changePassword({
      'current_password': _current.text,
      'new_password': _password.text,
    });
    if (!mounted || !ok) return;
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final loading = context.watch<AuthProvider>().isLoading;

    return Scaffold(
      appBar: AppBar(
        backgroundColor: AppColors.bg,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        foregroundColor: AppColors.navy,
        title: const Text(
          'Change password',
          style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              AppTextField(
                controller: _current,
                label: 'Current Password',
                hint: 'Enter current password',
                icon: Icons.lock_outline_rounded,
                obscure: _obscureCurrent,
                onToggleObscure: () =>
                    setState(() => _obscureCurrent = !_obscureCurrent),
                textInputAction: TextInputAction.next,
                errorText: _currentErr,
                onChanged: (_) => _validateField('current'),
              ),
              const SizedBox(height: 14),
              AppTextField(
                controller: _password,
                label: 'New Password',
                hint: 'Enter new password',
                icon: Icons.lock_outline_rounded,
                obscure: _obscure,
                onToggleObscure: () => setState(() => _obscure = !_obscure),
                textInputAction: TextInputAction.next,
                errorText: _passErr,
                onChanged: (_) => _validateField('password'),
              ),
              if (_password.text.isNotEmpty) ...[
                const SizedBox(height: 10),
                Row(
                  children: List.generate(3, (i) {
                    return Expanded(
                      child: Container(
                        height: 4,
                        margin: EdgeInsets.only(right: i < 2 ? 6 : 0),
                        decoration: BoxDecoration(
                          color: _strength > i
                              ? _strengthColor
                              : const Color(0xFFD8E0EA),
                          borderRadius: BorderRadius.circular(2),
                        ),
                      ),
                    );
                  }),
                ),
                const SizedBox(height: 6),
                Text(
                  _strengthLabel,
                  style: TextStyle(
                    color: _strengthColor,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
              const SizedBox(height: 14),
              AppTextField(
                controller: _confirm,
                label: 'Confirm Password',
                hint: 'Re-enter password',
                icon: Icons.lock_outline_rounded,
                obscure: _obscure2,
                onToggleObscure: () => setState(() => _obscure2 = !_obscure2),
                textInputAction: TextInputAction.done,
                errorText: _confirmErr,
                onChanged: (_) => _validateField('confirm'),
              ),
              const SizedBox(height: 24),
              GradientButton(
                label: 'Update password',
                loading: loading,
                onPressed: _submit,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
