import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'core/theme.dart';
import 'provider/auth_provider.dart';
import 'provider/caregiver_provider.dart';
import 'screens/splash_screen.dart';
import 'support/toast.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
    ),
  );
  runApp(const MediTwinApp());
}

class MediTwinApp extends StatelessWidget {
  const MediTwinApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => CaregiverProvider()),
      ],
      child: MaterialApp(
        title: 'MediTwin',
        debugShowCheckedModeBanner: false,
        scaffoldMessengerKey: ToastMessage.messengerKey,
        theme: AppTheme.light.copyWith(
          splashFactory: NoSplash.splashFactory,
          splashColor: Colors.transparent,
          highlightColor: Colors.transparent,
          hoverColor: Colors.transparent,
          focusColor: Colors.transparent,
        ),
        home: const SplashScreen(),
      ),
    );
  }
}
