import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import '../models/dependent_model.dart';
import '../models/parent_caregiver_model.dart';
import '../services/caregiver_service.dart';
import '../support/toast.dart';

class CaregiverProvider extends ChangeNotifier {
  static const _pageSize = 20;

  final List<DependentModel> _items = [];
  int _page = 1;
  int _totalPages = 1;
  bool _loading = false;
  bool _loadingMore = false;
  bool _submitting = false;
  String _error = '';

  List<DependentModel> get items => List.unmodifiable(_items);
  bool get loading => _loading;
  bool get loadingMore => _loadingMore;
  bool get submitting => _submitting;
  String get error => _error;
  bool get hasMore => _page < _totalPages;

  final List<ParentCaregiverModel> _parents = [];
  int _parentsPage = 1;
  int _parentsTotalPages = 1;
  bool _parentsLoading = false;
  bool _parentsLoadingMore = false;
  String _parentsError = '';

  List<ParentCaregiverModel> get parents => List.unmodifiable(_parents);
  bool get parentsLoading => _parentsLoading;
  bool get parentsLoadingMore => _parentsLoadingMore;
  String get parentsError => _parentsError;
  bool get hasMoreParents => _parentsPage < _parentsTotalPages;

  Future<void> fetchDependents({bool refresh = true}) async {
    if (refresh) {
      _loading = true;
      _error = '';
      notifyListeners();
    } else {
      if (_loadingMore || _loading || !hasMore) return;
      _loadingMore = true;
      notifyListeners();
    }

    final nextPage = refresh ? 1 : _page + 1;
    try {
      final res = await CaregiverService.getDependents(
        page: nextPage,
        pageSize: _pageSize,
      );
      final map = Map<String, dynamic>.from(res as Map);
      final rawItems = map['items'] is List ? map['items'] as List : const [];
      final parsed = rawItems
          .whereType<Map>()
          .map((e) => DependentModel.fromJson(Map<String, dynamic>.from(e)))
          .toList();

      if (refresh) _items.clear();
      _items.addAll(parsed);
      _page = (map['page'] is num) ? (map['page'] as num).toInt() : nextPage;
      _totalPages = (map['total_pages'] is num)
          ? (map['total_pages'] as num).toInt()
          : 1;
      if (_totalPages < 1) _totalPages = 1;
    } catch (e) {
      _error = _errorFrom(e);
      if (!refresh) ToastMessage.errorToast(_error);
    } finally {
      _loading = false;
      _loadingMore = false;
      notifyListeners();
    }
  }

  Future<String?> linkDependent(Map<String, dynamic> data) async {
    _setSubmitting(true);
    try {
      final res = await CaregiverService.linkDependent(data);
      final map = res is Map ? Map<String, dynamic>.from(res) : const {};
      final nested = map['data'] is Map ? map['data'] as Map : const {};
      final linkId = (map['link_id'] ??
              map['id'] ??
              nested['link_id'] ??
              nested['id'] ??
              '')
          .toString();
      final msg = map['message']?.toString();
      ToastMessage.successToast(
        (msg != null && msg.isNotEmpty) ? msg : 'OTP sent to patient email.',
      );
      return linkId;
    } catch (e) {
      ToastMessage.errorToast(_errorFrom(e));
      return null;
    } finally {
      _setSubmitting(false);
    }
  }

  Future<bool> confirmLink(Map<String, dynamic> data) async {
    _setSubmitting(true);
    try {
      final res = await CaregiverService.confirmLink(data);
      final msg = res is Map ? res['message']?.toString() : null;
      ToastMessage.successToast(
        (msg != null && msg.isNotEmpty) ? msg : 'Patient linked successfully.',
      );
      await fetchDependents(refresh: true);
      return true;
    } catch (e) {
      ToastMessage.errorToast(_errorFrom(e));
      return false;
    } finally {
      _setSubmitting(false);
    }
  }

  Future<bool> createDependent(Map<String, dynamic> data) async {
    _setSubmitting(true);
    try {
      final res = await CaregiverService.createDependent(data);
      final msg = res is Map ? res['message']?.toString() : null;
      ToastMessage.successToast(
        (msg != null && msg.isNotEmpty) ? msg : 'Patient added successfully.',
      );
      await fetchDependents(refresh: true);
      return true;
    } catch (e) {
      ToastMessage.errorToast(_errorFrom(e));
      return false;
    } finally {
      _setSubmitting(false);
    }
  }

  Future<bool> deleteDependent(String linkId) async {
    try {
      final res = await CaregiverService.deleteDependent(linkId);
      _items.removeWhere((e) => e.id == linkId);
      notifyListeners();
      final msg = res is Map ? res['message']?.toString() : null;
      ToastMessage.successToast(
        (msg != null && msg.isNotEmpty) ? msg : 'Patient removed.',
      );
      return true;
    } catch (e) {
      ToastMessage.errorToast(_errorFrom(e));
      return false;
    }
  }

  Future<void> fetchParents({bool refresh = true}) async {
    if (refresh) {
      _parentsLoading = true;
      _parentsError = '';
      notifyListeners();
    } else {
      if (_parentsLoadingMore || _parentsLoading || !hasMoreParents) return;
      _parentsLoadingMore = true;
      notifyListeners();
    }

    final nextPage = refresh ? 1 : _parentsPage + 1;
    try {
      final res = await CaregiverService.getParents(
        page: nextPage,
        pageSize: _pageSize,
      );
      final map = Map<String, dynamic>.from(res as Map);
      final rawItems = map['items'] is List ? map['items'] as List : const [];
      final parsed = rawItems
          .whereType<Map>()
          .map(
            (e) =>
                ParentCaregiverModel.fromJson(Map<String, dynamic>.from(e)),
          )
          .toList();

      if (refresh) _parents.clear();
      _parents.addAll(parsed);
      _parentsPage =
          (map['page'] is num) ? (map['page'] as num).toInt() : nextPage;
      _parentsTotalPages = (map['total_pages'] is num)
          ? (map['total_pages'] as num).toInt()
          : 1;
      if (_parentsTotalPages < 1) _parentsTotalPages = 1;
    } catch (e) {
      _parentsError = _errorFrom(e);
      if (!refresh) ToastMessage.errorToast(_parentsError);
    } finally {
      _parentsLoading = false;
      _parentsLoadingMore = false;
      notifyListeners();
    }
  }

  Future<bool> deleteParent(String linkId) async {
    try {
      final res = await CaregiverService.deleteParent(linkId);
      _parents.removeWhere((e) => e.id == linkId);
      notifyListeners();
      final msg = res is Map ? res['message']?.toString() : null;
      ToastMessage.successToast(
        (msg != null && msg.isNotEmpty) ? msg : 'Caregiver removed.',
      );
      return true;
    } catch (e) {
      ToastMessage.errorToast(_errorFrom(e));
      return false;
    }
  }

  void _setSubmitting(bool value) {
    _submitting = value;
    notifyListeners();
  }

  String _errorFrom(Object e) {
    if (e is! DioException) {
      debugPrint('Caregiver Error: $e');
      return 'An unexpected error occurred.';
    }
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
