import 'package:dio/dio.dart';
import '../config/env.dart';
import '../config/server_config.dart';
import '../storage/secure_storage.dart';

class AuthInterceptor extends QueuedInterceptor {
  final SecureStorageService _storage;
  final Dio _tokenDio;

  AuthInterceptor(this._storage)
      : _tokenDio = Dio(
          BaseOptions(
            baseUrl: Env.baseUrl,
            connectTimeout: const Duration(milliseconds: Env.connectTimeout),
            receiveTimeout: const Duration(milliseconds: Env.receiveTimeout),
          ),
        );

  @override
  void onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    // Adresse réglée dans l'application (peut changer sans redémarrer)
    options.baseUrl = ServerConfig.baseUrl;

    final isAuth = options.path.contains('/api/auth/login') ||
        options.path.contains('/api/auth/activate') ||
        options.path.contains('/api/auth/refresh');

    if (!isAuth) {
      final token = await _storage.getAccessToken();
      if (token != null) {
        options.headers['Authorization'] = 'Bearer $token';
      }
    }

    return handler.next(options);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) async {
    if (err.response?.statusCode == 401 &&
        !err.requestOptions.path.contains('/api/auth/login') &&
        !err.requestOptions.path.contains('/api/auth/refresh')) {
      final refreshToken = await _storage.getRefreshToken();
      if (refreshToken != null) {
        try {
          _tokenDio.options.baseUrl = ServerConfig.baseUrl;
          final res = await _tokenDio.post(
            '/api/auth/refresh',
            data: {'refresh_token': refreshToken},
          );

          if (res.statusCode == 200 && res.data != null) {
            final newAccess = res.data['access_token'] as String;
            final newRefresh = res.data['refresh_token'] as String;
            await _storage.saveTokens(
              accessToken: newAccess,
              refreshToken: newRefresh,
            );

            // Retry original request
            final reqOptions = err.requestOptions;
            reqOptions.headers['Authorization'] = 'Bearer $newAccess';
            final response = await _tokenDio.fetch(reqOptions);
            return handler.resolve(response);
          }
        } catch (_) {
          await _storage.clear();
        }
      } else {
        await _storage.clear();
      }
    }

    return handler.next(err);
  }
}

