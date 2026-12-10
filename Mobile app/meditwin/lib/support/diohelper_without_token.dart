import 'package:dio/dio.dart';
import 'logger.dart';

class DioHelperWithoutToken {
  static Future<Dio> getInstance() async {
    final dio = Dio();
    dio.options.headers["Accept"] = "application/json";
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          log.d('API call - ${options.method} - ${options.uri}');
          if (options.data != null) {
            log.d('Body - ${options.data}');
          }
          return handler.next(options);
        },
        onResponse: (response, handler) {
          log.d(
              'API Success - ${response.statusCode} - ${response.requestOptions.uri}');
          log.d(response.data);
          return handler.next(response);
        },
        onError: (e, handler) {
          if (e.response != null) {
            log.d(
                'API Error - ${e.response!.statusCode} - ${e.response!.statusMessage}');
            log.d(e.response!.data);
          }
          return handler.next(e);
        },
      ),
    );
    return dio;
  }
}
