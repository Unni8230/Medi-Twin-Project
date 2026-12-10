import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/auth.dart';
import '../core/theme.dart';
import '../provider/auth_provider.dart';
import '../widgets/common.dart';
import 'authentications/login_screen.dart';
import 'doctor/doctor_appnav.dart';
import 'patient/patient_appnav.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen>
    with SingleTickerProviderStateMixin {
  late final AnimationController _pulse;

  @override
  void initState() {
    super.initState();
    _pulse = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1800),
    )..repeat();
    Future.delayed(const Duration(seconds: 3), _goNext);
  }

  Future<void> _goNext() async {
    final loggedIn = await context.read<AuthProvider>().restoreSession();
    if (!mounted) return;
    final next = loggedIn
        ? (AuthStore.instance.role == 'doctor'
            ? const DoctorAppNav()
            : const PatientAppNav())
        : const LoginScreen();
    Navigator.of(context).pushReplacement(fadeSlideRoute(next));
  }

  @override
  void dispose() {
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        color: AppColors.primary,
        child: Center(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _LogoBadge(),
                    SizedBox(width: 16),
                    Flexible(
                      child: BrandWordmark(
                        light: true,
                        titleSize: 28,
                        tagSize: 12,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 36),
                SizedBox(
                  width: 160,
                  height: 40,
                  child: AnimatedBuilder(
                    animation: _pulse,
                    builder: (_, __) => CustomPaint(
                      painter: _EcgPainter(_pulse.value),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _LogoBadge extends StatelessWidget {
  const _LogoBadge();

  @override
  Widget build(BuildContext context) {
    const logoSize = 72.0;
    const logoRadius = 20.0;
    const pad = 6.0;
    return Container(
      padding: const EdgeInsets.all(pad),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.22),
        borderRadius: BorderRadius.circular(logoRadius + pad),
        border: Border.all(
          color: Colors.white.withValues(alpha: 0.4),
        ),
      ),
      child: const AppLogo(size: logoSize, radius: logoRadius),
    );
  }
}

class _EcgPainter extends CustomPainter {
  _EcgPainter(this.t);
  final double t;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.white.withValues(alpha: 0.55)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..strokeCap = StrokeCap.round;

    final path = Path();
    final mid = size.height / 2;
    final progress = (t * 1.2).clamp(0.0, 1.0);
    final endX = size.width * progress;

    path.moveTo(0, mid);
    for (double x = 0; x <= endX; x += 2) {
      final nx = x / size.width;
      double y = mid;
      final local = (nx * 4) % 1.0;
      if (local > 0.35 && local < 0.45) {
        y = mid - math.sin((local - 0.35) / 0.1 * math.pi) * 16;
      } else if (local > 0.45 && local < 0.55) {
        y = mid + math.sin((local - 0.45) / 0.1 * math.pi) * 10;
      }
      path.lineTo(x, y);
    }
    canvas.drawPath(path, paint);
  }

  @override
  bool shouldRepaint(covariant _EcgPainter old) => old.t != t;
}
