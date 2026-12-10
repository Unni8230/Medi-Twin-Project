import 'package:flutter/material.dart';
import 'package:pinput/pinput.dart';
import 'package:provider/provider.dart';
import '../../../core/theme.dart';
import '../../../provider/caregiver_provider.dart';
import '../../../widgets/common.dart';

class ConfirmDependentOtpScreen extends StatefulWidget {
  const ConfirmDependentOtpScreen({
    super.key,
    required this.email,
    required this.linkId,
  });

  final String email;
  final String linkId;

  @override
  State<ConfirmDependentOtpScreen> createState() =>
      _ConfirmDependentOtpScreenState();
}

class _ConfirmDependentOtpScreenState extends State<ConfirmDependentOtpScreen> {
  final _pin = TextEditingController();
  String? _error;

  @override
  void dispose() {
    _pin.dispose();
    super.dispose();
  }

  Future<void> _verify() async {
    if (_pin.text.trim().length < 6) {
      setState(() => _error = 'Enter the 6-digit OTP');
      return;
    }
    final ok = await context.read<CaregiverProvider>().confirmLink({
      'email': widget.email,
      'link_id': widget.linkId,
      'otp': _pin.text.trim(),
    });
    if (!mounted || !ok) return;
    Navigator.of(context)
      ..pop()
      ..pop();
  }

  @override
  Widget build(BuildContext context) {
    final loading = context.watch<CaregiverProvider>().submitting;
    final defaultTheme = PinTheme(
      width: 48,
      height: 45,
      textStyle: const TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w700,
        color: AppColors.navy,
      ),
      decoration: BoxDecoration(
        color: AppColors.field,
        borderRadius: BorderRadius.circular(16),
      ),
    );

    return Scaffold(
      appBar: AppBar(
        backgroundColor: AppColors.bg,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        foregroundColor: AppColors.navy,
        title: const Text(
          'Verify OTP',
          style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Enter verification code',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 6),
              Text(
                'We sent a 6-digit OTP to ${widget.email}. Ask the patient to share it to confirm the link.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 24),
              Center(
                child: Pinput(
                  controller: _pin,
                  length: 6,
                  defaultPinTheme: defaultTheme,
                  focusedPinTheme: defaultTheme.copyWith(
                    decoration: BoxDecoration(
                      color: AppColors.field,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: AppColors.teal, width: 1.5),
                    ),
                  ),
                  errorPinTheme: defaultTheme.copyWith(
                    decoration: BoxDecoration(
                      color: AppColors.field,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: AppColors.error, width: 1.5),
                    ),
                  ),
                  forceErrorState: _error != null,
                  onChanged: (_) => setState(() => _error = null),
                ),
              ),
              if (_error != null)
                Padding(
                  padding: const EdgeInsets.only(top: 10),
                  child: Center(
                    child: Text(
                      _error!,
                      style: const TextStyle(
                        color: AppColors.error,
                        fontSize: 12,
                      ),
                    ),
                  ),
                ),
              const SizedBox(height: 28),
              GradientButton(
                label: 'Confirm & Link',
                loading: loading,
                onPressed: _verify,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
