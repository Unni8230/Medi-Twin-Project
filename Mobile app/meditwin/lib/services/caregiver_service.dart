import '../networking/constant.dart';
import '../support/diohelper_with_token.dart';

class CaregiverService {
  static Future getDependents({int page = 1, int pageSize = 20}) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.get(
      '$baseUrl/patients/me/dependents',
      queryParameters: {'page': page, 'page_size': pageSize},
    );
    return response.data;
  }

  static Future linkDependent(Map<String, dynamic> data) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.post(
      '$baseUrl/patients/me/dependent-links',
      data: data,
    );
    return response.data;
  }

  static Future confirmLink(Map<String, dynamic> data) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.post(
      '$baseUrl/patients/me/dependent-links/confirm',
      data: data,
    );
    return response.data;
  }

  static Future createDependent(Map<String, dynamic> data) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.post(
      '$baseUrl/patients/me/dependents',
      data: data,
    );
    return response.data;
  }

  static Future deleteDependent(String linkId) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.delete(
      '$baseUrl/patients/me/dependents/$linkId',
    );
    return response.data;
  }

  static Future getParents({int page = 1, int pageSize = 20}) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.get(
      '$baseUrl/patients/me/parents',
      queryParameters: {'page': page, 'page_size': pageSize},
    );
    return response.data;
  }

  static Future deleteParent(String linkId) async {
    final dio = await DioHelperWithToken.getInstance();
    final response = await dio.delete(
      '$baseUrl/patients/me/parents/$linkId',
    );
    return response.data;
  }
}
