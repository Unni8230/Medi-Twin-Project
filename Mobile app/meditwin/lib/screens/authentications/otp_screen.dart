import 'dart:async';
import 'package:flutter/material.dart';
import 'package:pinput/pinput.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';
import 'reset_password_screen.dart';

class OtpScreen extends StatefulWidget {
  const OtpScreen({super.key, required this.email});

  final String email;

  @override
  State<OtpScreen> createState() => _OtpScreenState();
}

class _OtpScreenState extends State<OtpScreen> {
  static const _resendSeconds = 60;

  final _pin = TextEditingController();
  final _focus = FocusNode();
  String? _otpErr;
  bool _resending = false;
  int _secondsLeft = _resendSeconds;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _startCooldown();
  }

  @override
  void dispose() {
    _timer?.cancel();
    _pin.dispose();
    _focus.dispose();
    super.dispose();
  }

  void _startCooldown() {
    _timer?.cancel();
    setState(() => _secondsLeft = _resendSeconds);
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_secondsLeft <= 1) {
        t.cancel();
        setState(() => _secondsLeft = 0);
      } else {
        setState(() => _secondsLeft--);
      }
    });
  }

  bool get _canResend => _secondsLeft == 0 && !_resending;

  bool _validate() {
    _otpErr = _pin.text.length < 6 ? 'Enter the 6-digit code' : null;
    setState(() {});
    return _otpErr == null;
  }

  void _verify() {
    if (!_validate()) return;
    Navigator.of(context).pushReplacement(
      fadeSlideRoute(
        ResetPasswordScreen(email: widget.email, otp: _pin.text),
      ),
    );
  }

  Future<void> _resend() async {
    if (!_canResend) return;
    setState(() => _resending = true);
    final ok = await context.read<AuthProvider>().resendOtp({
      'email': widget.email,
    });
    if (!mounted) return;
    setState(() => _resending = false);
    if (!ok) return;
    _startCooldown();
  }

  PinTheme _fieldTheme({Color? borderColor}) {
    final hasBorder = borderColor != null;
    return PinTheme(
      height: 45,
      textStyle: const TextStyle(
        color: AppColors.navy,
        fontSize: 18,
        fontWeight: FontWeight.w700,
      ),
      decoration: BoxDecoration(
        color: AppColors.field,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: borderColor ?? Colors.transparent,
          width: hasBorder ? 1.5 : 0,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final defaultTheme = _fieldTheme();
    final focusedTheme = _fieldTheme(borderColor: AppColors.teal);
    final errorTheme = _fieldTheme(borderColor: AppColors.error);

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 24, 16, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Verify OTP',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 8),
              Text.rich(
                TextSpan(
                  style: Theme.of(context).textTheme.bodyMedium,
                  children: [
                    const TextSpan(text: 'Enter the 6-digit code sent to '),
                    TextSpan(
                      text: widget.email,
                      style: const TextStyle(
                        color: AppColors.navy,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 32),
              LayoutBuilder(
                builder: (context, constraints) {
                  const gap = 8.0;
                  final boxW = (constraints.maxWidth - gap * 5) / 6;
                  return Pinput(
                    length: 6,
                    controller: _pin,
                    focusNode: _focus,
                    keyboardType: TextInputType.number,
                    defaultPinTheme: defaultTheme.copyWith(width: boxW),
                    focusedPinTheme: focusedTheme.copyWith(width: boxW),
                    submittedPinTheme: defaultTheme.copyWith(width: boxW),
                    followingPinTheme: defaultTheme.copyWith(width: boxW),
                    errorPinTheme: errorTheme.copyWith(width: boxW),
                    forceErrorState: _otpErr != null,
                    separatorBuilder: (_) => const SizedBox(width: gap),
                    cursor: Align(
                      alignment: Alignment.center,
                      child: Container(
                        width: 2,
                        height: 22,
                        color: AppColors.primary,
                      ),
                    ),
                    onChanged: (_) {
                      if (_otpErr != null) setState(() => _otpErr = null);
                    },
                    onCompleted: (_) => _focus.unfocus(),
                  );
                },
              ),
              if (_otpErr != null)
                Padding(
                  padding: const EdgeInsets.only(top: 8, left: 4),
                  child: Text(
                    _otpErr!,
                    style: const TextStyle(color: AppColors.error, fontSize: 12),
                  ),
                ),
              const SizedBox(height: 24),
              GradientButton(
                label: 'Verify OTP',
                onPressed: _verify,
              ),
              const SizedBox(height: 20),
              Center(
                child: _resending
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Wrap(
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          Text(
                            "Didn't receive the code? ",
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                          if (_canResend)
                            GestureDetector(
                              onTap: _resend,
                              child: const Text(
                                'Resend',
                                style: TextStyle(
                                  color: AppColors.primary,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 14,
                                ),
                              ),
                            )
                          else
                            Text(
                              'Resend in ${_secondsLeft}s',
                              style: const TextStyle(
                                color: AppColors.muted,
                                fontWeight: FontWeight.w600,
                                fontSize: 14,
                              ),
                            ),
                        ],
                      ),
              ),
              const SizedBox(height: 16),
              Center(
                child: GestureDetector(
                  onTap: () => Navigator.pop(context),
                  child: const Text(
                    'Change Email',
                    style: TextStyle(
                      color: AppColors.muted,
                      fontWeight: FontWeight.w600,
                      fontSize: 13,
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
