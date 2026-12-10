import '../networking/constant.dart';
import '../support/diohelper_with_token.dart';
import '../support/diohelper_without_token.dart';

class AuthService {
  static Future login(Map<String, dynamic> data) async {
    final dio = await DioHelperWithoutToken.getInstance();
    final response = await dio.post('$baseUrl/auth/login', data: data);
    return response.data;
  }

  static Future signup(Map<String, dynamic> data) async {
    final dio = await DioHelperWithoutToken.getInstance();
    final response = await dio.post('$baseUrl/auth/signup', data: data);
    return response.data;
  }

  static Future forgotPassword(Map<String, dynamic> data) async {
    final dio = await DioHelperWithoutToken.getInstance();
    final response = await dio.post(
      '$baseUrl/auth/forgot-password',
      data: data,
    );
    return response.data;
  }

  static Future resetPassword(Map<String, dynamic> data) async {
    final dio = await DioHelperWithoutToken.getInstance();
    final response = await dio.post(
      '$baseUrl/auth/reset-password',
      data: data,
    );
    return response.data;
  }

  static Future getProfile() async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.get('$baseUrl/auth/me');
    return response.data;
  }

  static Future updateProfile(Map<String, dynamic> data) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.patch('$baseUrl/auth/me', data: data);
    return response.data;
  }

  static Future changePassword(Map<String, dynamic> data) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.post('$baseUrl/auth/change-password', data: data);
    return response.data;
  }

  static Future logout(Map<String, dynamic> data) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.post('$baseUrl/auth/logout', data: data);
    return response.data;
  }
}
