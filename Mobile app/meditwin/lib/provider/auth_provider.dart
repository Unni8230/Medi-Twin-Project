import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../core/auth.dart';
import '../models/user_model.dart';
import '../services/auth_service.dart';
import '../support/toast.dart';

class AuthProvider extends ChangeNotifier {
  static const _accessKey = 'access_token';
  static const _refreshKey = 'refresh_token';
  static const _nameKey = 'user_name';
  static const _emailKey = 'user_email';
  static const _roleKey = 'user_role';

  bool _isLoading = false;
  String _errorMessage = '';
  String _refreshToken = '';
  Map<String, dynamic>? _response;
  UserModel? _user;
  bool _profileLoading = false;
  String _profileError = '';

  UserModel? get user => _user;
  bool get profileLoading => _profileLoading;
  String get profileError => _profileError;
  bool get isLoading => _isLoading;
  String get errorMessage => _errorMessage;
  Map<String, dynamic>? get response => _response;

  Future<bool> login(Map<String, dynamic> data) {
    return _run(
      () => AuthService.login(data),
      saveSession: true,
      request: data,
    );
  }

  Future<bool> signUp(Map<String, dynamic> data) {
    return _run(
      () => AuthService.signup(data),
      saveSession: true,
      request: data,
    );
  }

  Future<bool> forgotPassword(Map<String, dynamic> data) {
    return _run(
      () => AuthService.forgotPassword(data),
      showSuccessToast: true,
    );
  }

  Future<bool> resendOtp(Map<String, dynamic> data) => forgotPassword(data);

  Future<bool> resetPassword(Map<String, dynamic> data) {
    return _run(
      () => AuthService.resetPassword(data),
      showSuccessToast: true,
    );
  }

  Future<bool> changePassword(Map<String, dynamic> data) {
    return _run(
      () => AuthService.changePassword(data),
      showSuccessToast: true,
    );
  }

  Future<bool> restoreSession() async {
    final token = await _readStored(_accessKey);
    if (token.isEmpty) return false;
    final name = await _readStored(_nameKey);
    final email = await _readStored(_emailKey);
    final role = await _readStored(_roleKey);
    AuthStore.instance.login(
      email: email,
      name: name.isEmpty ? null : name,
      role: role.isEmpty ? 'patient' : role,
    );
    return true;
  }

  Future<void> fetchProfile() async {
    _profileLoading = true;
    _profileError = '';
    notifyListeners();
    try {
      final response = await AuthService.getProfile();
      final json = Map<String, dynamic>.from(response as Map);
      final userJson = json['user'] is Map ? json['user'] as Map : json;
      _user = UserModel.fromJson(Map<String, dynamic>.from(userJson));
      AuthStore.instance.login(email: _user!.email, name: _user!.name);
    } catch (e) {
      _profileError = _errorFrom(e);
    } finally {
      _profileLoading = false;
      notifyListeners();
    }
  }

  Future<bool> updateProfile(Map<String, dynamic> data) async {
    _setLoading(true);
    _errorMessage = '';
    try {
      final response = await AuthService.updateProfile(data);
      final json = response is Map
          ? Map<String, dynamic>.from(response)
          : <String, dynamic>{};
      final userJson = json['user'] is Map ? json['user'] as Map : null;
      if (userJson != null) {
        _user = UserModel.fromJson(Map<String, dynamic>.from(userJson));
      } else if (_user != null) {
        _user = UserModel(
          id: _user!.id,
          name: (data['name'] ?? _user!.name).toString(),
          email: _user!.email,
          phoneNumber: (data['phone_number'] ?? _user!.phoneNumber).toString(),
          gender: (data['gender'] ?? _user!.gender).toString(),
          dateOfBirth: (data['date_of_birth'] ?? _user!.dateOfBirth).toString(),
          role: _user!.role,
          specialization: _user!.specialization,
          isActive: _user!.isActive,
        );
      }
      if (_user != null) {
        AuthStore.instance.login(email: _user!.email, name: _user!.name);
        await _store(_nameKey, _user!.name);
      }
      final msg = json['message']?.toString();
      ToastMessage.successToast(
        (msg != null && msg.isNotEmpty) ? msg : 'Profile updated.',
      );
      return true;
    } catch (e) {
      return _fail(_errorFrom(e));
    } finally {
      _setLoading(false);
    }
  }

  Future<bool> logout() async {
    _setLoading(true);
    _errorMessage = '';
    try {
      final refresh = _refreshToken.isNotEmpty
          ? _refreshToken
          : await _readStored(_refreshKey);
      if (refresh.isEmpty) {
        return _fail('Session not found. Please login again.');
      }

      final response = await AuthService.logout({'refresh_token': refresh});
      final message =
          response is Map ? response['message']?.toString() : null;

      await _clearSession();
      ToastMessage.successToast(
        (message != null && message.isNotEmpty) ? message : 'Logged out.',
      );
      return true;
    } catch (e) {
      return _fail(_errorFrom(e));
    } finally {
      _setLoading(false);
    }
  }

  Future<bool> _run(
    Future Function() apiCall, {
    bool showSuccessToast = false,
    bool saveSession = false,
    Map<String, dynamic>? request,
  }) async {
    _setLoading(true);
    _errorMessage = '';
    try {
      final data = Map<String, dynamic>.from(await apiCall() as Map);
      _response = data;
      debugPrint('Auth response: $data');

      if (saveSession) await _saveSession(data, request ?? const {});

      final msg = data['message']?.toString();
      if (showSuccessToast && msg != null && msg.isNotEmpty) {
        ToastMessage.successToast(msg);
      }
      return true;
    } catch (e) {
      return _fail(_errorFrom(e));
    } finally {
      _setLoading(false);
    }
  }

  Future<void> _saveSession(
    Map<String, dynamic> data,
    Map<String, dynamic> request,
  ) async {
    final source = data['data'] is Map
        ? Map<String, dynamic>.from(data['data'] as Map)
        : data;
    final user = source['user'] is Map ? source['user'] as Map : const {};

    final access = (source['access_token'] ?? '').toString();
    final refresh = (source['refresh_token'] ?? '').toString();
    final name = (user['name'] ?? request['name'] ?? '').toString();
    final email = (user['email'] ?? request['email'] ?? '').toString();
    final role = (user['role'] ?? request['role'] ?? 'patient').toString();

    _refreshToken = refresh;
    await _store(_accessKey, access);
    await _store(_refreshKey, refresh);
    await _store(_nameKey, name);
    await _store(_emailKey, email);
    await _store(_roleKey, role.toLowerCase());
  }

  Future<void> _store(String key, String value) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(key, value);
    } catch (e) {
      debugPrint('Failed to save $key: $e');
    }
  }

  Future<String> _readStored(String key) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getString(key) ?? '';
    } catch (e) {
      debugPrint('Failed to read $key: $e');
      return '';
    }
  }

  Future<void> _clearSession() async {
    _refreshToken = '';
    _response = null;
    _user = null;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_accessKey);
      await prefs.remove(_refreshKey);
      await prefs.remove(_nameKey);
      await prefs.remove(_emailKey);
      await prefs.remove(_roleKey);
    } catch (e) {
      debugPrint('Failed to clear session: $e');
    }
  }

  void _setLoading(bool value) {
    _isLoading = value;
    notifyListeners();
  }

  bool _fail(String message) {
    _errorMessage = message;
    ToastMessage.errorToast(message);
    return false;
  }

  String _errorFrom(Object e) {
    if (e is! DioException) {
      debugPrint('General Error: $e');
      return 'An unexpected error occurred.';
    }
    debugPrint('Dio Error: ${e.response?.data ?? e.message}');
    if (e.response == null) {
      return 'Network error. Please check your internet connection.';
    }
    final data = e.response?.data;
    if (data is Map) {
      final error = data['error'];
      if (error is Map && error['message'] != null) {
        return error['message'].toString();
      }
      if (data['message'] != null) {
        return data['message'].toString();
      }
    }
    return 'An error occurred. Please try again.';
  }
}
