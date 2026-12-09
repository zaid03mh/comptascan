import '../../../core/storage/secure_storage.dart';
import '../domain/user.dart';
import 'auth_api.dart';

class AuthRepository {
  final AuthApi _api;
  final SecureStorageService _storage;

  AuthRepository(this._api, this._storage);

  Future<User?> getCachedUser() async {
    final userData = await _storage.getUser();
    if (userData != null) {
      return User.fromJson(userData);
    }
    return null;
  }

  Future<User> login(String email, String motDePasse) async {
    final authToken = await _api.login(email, motDePasse);

    await _storage.saveTokens(
      accessToken: authToken.accessToken,
      refreshToken: authToken.refreshToken,
    );
    await _storage.saveUser(authToken.user.toJson());

    return authToken.user;
  }

  Future<void> logout() async {
    final refresh = await _storage.getRefreshToken();
    if (refresh != null) {
      await _api.logout(refresh);
    }
    await _storage.clear();
  }
}

