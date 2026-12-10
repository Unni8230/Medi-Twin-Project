import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';
import 'login_screen.dart';

class ResetPasswordScreen extends StatefulWidget {
  const ResetPasswordScreen({
    super.key,
    required this.email,
    required this.otp,
  });

  final String email;
  final String otp;

  @override
  State<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends State<ResetPasswordScreen> {
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _obscure = true;
  bool _obscure2 = true;
  String? _passErr;
  String? _confirmErr;

  @override
  void dispose() {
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
      _password.text.length >= 8 && _confirm.text == _password.text;

  void _validateLive() {
    setState(() {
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

  Future<void> _reset() async {
    _validateLive();
    if (!_isValid) return;
    final auth = context.read<AuthProvider>();
    final ok = await auth.resetPassword({
      'email': widget.email,
      'otp': widget.otp,
      'new_password': _password.text,
    });
    if (!mounted || !ok) return;
    Navigator.of(context).pushAndRemoveUntil(
      fadeSlideRoute(const LoginScreen()),
      (_) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final loading = context.watch<AuthProvider>().isLoading;
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 24, 16, 24),
          keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Reset Password',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 8),
              Text(
                'Create a new password for ${widget.email}',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 32),
              AppTextField(
                controller: _password,
                label: 'New Password',
                hint: 'Enter new password',
                icon: Icons.lock_outline_rounded,
                obscure: _obscure,
                onToggleObscure: () => setState(() => _obscure = !_obscure),
                errorText: _passErr,
                onChanged: (_) => _validateLive(),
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
                errorText: _confirmErr,
                onChanged: (_) => _validateLive(),
              ),
              const SizedBox(height: 24),
              GradientButton(
                label: 'Reset Password',
                loading: loading,
                enabled: _isValid,
                onPressed: _isValid ? _reset : null,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
