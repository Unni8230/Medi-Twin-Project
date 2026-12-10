import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AppColors {
  static const primary = Color(0xFF0A6EBD);
  static const teal = Color(0xFF00C2B8);
  static const navy = Color(0xFF0B1F3A);
  static const bg = Color(0xFFF5F9FC);
  static const mint = Color(0xFFE0F7F5);
  static const error = Color(0xFFE53935);
  static const muted = Color(0xFF6B7C93);
  static const field = Color(0xFFEEF3F8);
  static const white = Colors.white;
}

class AppTheme {
  static ThemeData get light {
    final base = GoogleFonts.plusJakartaSansTextTheme();
    return ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: AppColors.bg,
      colorScheme: ColorScheme.fromSeed(
        seedColor: AppColors.primary,
        primary: AppColors.primary,
        surface: AppColors.bg,
      ),
      textTheme: base.copyWith(
        headlineLarge: base.headlineLarge?.copyWith(
          color: AppColors.navy,
          fontWeight: FontWeight.w700,
          fontSize: 24,
        ),
        headlineMedium: base.headlineMedium?.copyWith(
          color: AppColors.navy,
          fontWeight: FontWeight.w700,
          fontSize: 20,
        ),
        titleMedium: base.titleMedium?.copyWith(
          color: AppColors.navy,
          fontWeight: FontWeight.w600,
          fontSize: 15,
        ),
        bodyMedium: base.bodyMedium?.copyWith(
          color: AppColors.muted,
          fontSize: 13,
          height: 1.45,
        ),
        bodySmall: base.bodySmall?.copyWith(
          color: AppColors.muted,
          fontSize: 12,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.field,
        isDense: true,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: BorderSide.none,
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: BorderSide.none,
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.teal, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.error),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.error, width: 1.5),
        ),
        hintStyle: const TextStyle(color: AppColors.muted, fontSize: 13),
        errorStyle: const TextStyle(color: AppColors.error, fontSize: 11.5),
      ),
    );
  }
}
