import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';
import 'otp_screen.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _email = TextEditingController();
  String? _emailErr;

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  bool _validate() {
    final e = _email.text.trim();
    _emailErr = e.isEmpty
        ? 'Email is required'
        : !RegExp(r'^[\w.\-+]+@[\w.\-]+\.\w+$').hasMatch(e)
            ? 'Enter a valid email'
            : null;
    setState(() {});
    return _emailErr == null;
  }

  Future<void> _sendOtp() async {
    if (!_validate()) return;
    final auth = context.read<AuthProvider>();
    final ok = await auth.forgotPassword({'email': _email.text.trim()});
    if (!mounted || !ok) return;
    Navigator.of(context).push(
      fadeSlideRoute(OtpScreen(email: _email.text.trim())),
    );
  }

  @override
  Widget build(BuildContext context) {
    final loading = context.watch<AuthProvider>().isLoading;
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 24, 16, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Forgot Password',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 8),
              Text(
                'Enter your email and we\'ll send you a verification code',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 32),
              AppTextField(
                controller: _email,
                label: 'Email',
                hint: 'Enter your email',
                icon: Icons.mail_outline_rounded,
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.done,
                errorText: _emailErr,
                onChanged: (_) {
                  if (_emailErr != null) setState(() => _emailErr = null);
                },
              ),
              const SizedBox(height: 24),
              GradientButton(
                label: 'Send OTP',
                loading: loading,
                onPressed: _sendOtp,
              ),
              const SizedBox(height: 20),
              Center(
                child: GestureDetector(
                  onTap: () => Navigator.pop(context),
                  child: const Text(
                    'Back to Login',
                    style: TextStyle(
                      color: AppColors.primary,
                      fontWeight: FontWeight.w700,
                      fontSize: 14,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
