import '../../../core/network/dio_client.dart';
import '../domain/user.dart';

class AuthApi {
  final DioClient _client;

  AuthApi(this._client);

  Future<AuthToken> login(String email, String motDePasse) async {
    final response = await _client.dio.post(
      '/api/auth/login',
      data: {
        'email': email,
        'password': motDePasse,
      },
    );

    return AuthToken.fromJson(response.data as Map<String, dynamic>, email);
  }

  Future<User> getMe() async {
    final response = await _client.dio.get('/api/auth/me');
    return User.fromJson(response.data as Map<String, dynamic>);
  }

  Future<void> logout(String refreshToken) async {
    try {
      await _client.dio.post(
        '/api/auth/logout',
        data: {'refresh_token': refreshToken},
      );
    } catch (_) {}
  }
}
