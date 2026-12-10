import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/auth.dart';
import '../../core/theme.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';
import '../../widgets/success_sheet.dart';
import 'forgot_password_screen.dart';
import '../doctor/doctor_appnav.dart';
import '../patient/patient_appnav.dart';
import 'register_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _obscure = true;
  String? _emailErr;
  String? _passErr;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  bool _validate() {
    final e = _email.text.trim();
    final p = _password.text;
    _emailErr = e.isEmpty
        ? 'Email is required'
        : !RegExp(r'^[\w.\-+]+@[\w.\-]+\.\w+$').hasMatch(e)
            ? 'Enter a valid email'
            : null;
    _passErr = p.isEmpty ? 'Password is required' : null;
    setState(() {});
    return _emailErr == null && _passErr == null;
  }

  Future<void> _login() async {
    if (!_validate()) return;
    final auth = context.read<AuthProvider>();
    final ok = await auth.login({
      'email': _email.text.trim(),
      'password': _password.text,
    });
    if (!mounted || !ok) return;
    final user = auth.response?['user'];
    final name = user is Map ? user['name']?.toString() : null;
    final role = (user is Map ? user['role']?.toString() : null) ?? 'patient';
    AuthStore.instance.login(
      email: _email.text.trim(),
      name: name,
      role: role,
    );
    await showSuccessSheet(
      context,
      title: 'Login successful',
      message: 'Welcome back, ${AuthStore.instance.name}!',
    );
    if (!mounted) return;
    final next = role.toLowerCase() == 'doctor'
        ? const DoctorAppNav()
        : const PatientAppNav();
    Navigator.of(context).pushReplacement(fadeSlideRoute(next));
  }

  @override
  Widget build(BuildContext context) {
    final loading = context.watch<AuthProvider>().isLoading;
    return Scaffold(
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            return SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
              child: ConstrainedBox(
                constraints: BoxConstraints(minHeight: constraints.maxHeight - 32),
                child: IntrinsicHeight(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const SizedBox(height: 24),
                      const AuthHeader(
                        title: 'Welcome Back',
                        subtitle: 'Sign in to continue your health journey',
                      ),
                      const SizedBox(height: 40),
                      AppTextField(
                        controller: _email,
                        label: 'Email',
                        hint: 'Enter your email',
                        icon: Icons.mail_outline_rounded,
                        keyboardType: TextInputType.emailAddress,
                        textInputAction: TextInputAction.next,
                        errorText: _emailErr,
                        onChanged: (_) {
                          if (_emailErr != null) setState(() => _emailErr = null);
                        },
                      ),
                      const SizedBox(height: 16),
                      AppTextField(
                        controller: _password,
                        label: 'Password',
                        hint: 'Enter your password',
                        icon: Icons.lock_outline_rounded,
                        obscure: _obscure,
                        onToggleObscure: () =>
                            setState(() => _obscure = !_obscure),
                        textInputAction: TextInputAction.done,
                        errorText: _passErr,
                        onChanged: (_) {
                          if (_passErr != null) setState(() => _passErr = null);
                        },
                      ),
                      const SizedBox(height: 12),
                      Align(
                        alignment: Alignment.centerRight,
                        child: GestureDetector(
                          onTap: () => Navigator.of(context).push(
                            fadeSlideRoute(const ForgotPasswordScreen()),
                          ),
                          behavior: HitTestBehavior.opaque,
                          child: const Padding(
                            padding: EdgeInsets.symmetric(
                              vertical: 8,
                              horizontal: 4,
                            ),
                            child: Text(
                              'Forgot Password?',
                              style: TextStyle(
                                color: AppColors.primary,
                                fontWeight: FontWeight.w600,
                                fontSize: 13,
                              ),
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(height: 8),
                      GradientButton(
                        label: 'Login',
                        loading: loading,
                        onPressed: _login,
                      ),
                      const SizedBox(height: 20),
                      Center(
                        child: Wrap(
                          crossAxisAlignment: WrapCrossAlignment.center,
                          children: [
                            Text(
                              "Don't have an account? ",
                              style: Theme.of(context).textTheme.bodyMedium,
                            ),
                            GestureDetector(
                              onTap: () => Navigator.of(context)
                                  .push(fadeSlideRoute(const RegisterScreen())),
                              child: const Text(
                                'Register',
                                style: TextStyle(
                                  color: AppColors.primary,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 14,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}
