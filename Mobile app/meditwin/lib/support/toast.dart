import 'package:flutter/material.dart';
import '../core/theme.dart';

class ToastMessage {
  static final messengerKey = GlobalKey<ScaffoldMessengerState>();

  static void successToast(String message) {
    _show(message, AppColors.teal);
  }

  static void errorToast(String message) {
    _show(message, AppColors.error);
  }

  static void _show(String message, Color color) {
    final messenger = messengerKey.currentState;
    if (messenger == null || message.trim().isEmpty) return;
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(message),
          backgroundColor: color,
          behavior: SnackBarBehavior.floating,
        ),
      );
  }
}
