import 'package:dio/dio.dart';
import '../storage/secure_storage.dart';
import 'env.dart';

/// Adresse du serveur ComptaScan, réglable depuis l'écran de connexion.
///
/// L'IP du PC qui héberge le backend change selon le réseau (Wi-Fi, partage de
/// connexion, USB avec `adb reverse`) : elle est donc enregistrée sur le téléphone
/// au lieu d'être figée dans l'APK. `API_BASE_URL` ne sert que de valeur initiale.
class ServerConfig {
  ServerConfig._();

  static String baseUrl = Env.baseUrl;

  static Future<void> load(SecureStorageService storage) async {
    final saved = await storage.getServerUrl();
    if (saved != null && saved.isNotEmpty) baseUrl = _upgradeToHttps(saved);
  }

  /// Une adresse « http:// » enregistrée pour un serveur en ligne (anciennes versions de
  /// l'app) passe en HTTPS : le serveur redirige le HTTP, ce qui casse les requêtes POST.
  static String _upgradeToHttps(String url) {
    if (!url.startsWith('http://')) return url;
    final rest = url.substring('http://'.length);
    return _isLocalHost(rest) ? url : 'https://$rest';
  }

  static Future<void> save(SecureStorageService storage, String url) async {
    baseUrl = normalize(url);
    await storage.saveServerUrl(baseUrl);
  }

  /// Sans protocole : « http:// » pour un PC du réseau local (192.168.x.x, 10.x.x.x,
  /// localhost), « https:// » pour un serveur en ligne. Le « / » final est retiré.
  static String normalize(String input) {
    var url = input.trim();
    if (url.isEmpty) return Env.baseUrl;
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      url = _isLocalHost(url) ? 'http://$url' : 'https://$url';
    }
    while (url.endsWith('/')) {
      url = url.substring(0, url.length - 1);
    }
    return url;
  }

  static bool _isLocalHost(String hostAndPort) {
    final host = hostAndPort.split('/').first.split(':').first;
    if (host == 'localhost' || host.startsWith('127.') || host.startsWith('10.') ||
        host.startsWith('192.168.')) {
      return true;
    }
    final m = RegExp(r'^172\.(\d+)\.').firstMatch(host);
    final second = m == null ? null : int.tryParse(m.group(1)!);
    return second != null && second >= 16 && second <= 31;
  }

  /// Teste l'adresse. Renvoie l'adresse réellement utilisable (après une éventuelle
  /// redirection HTTP → HTTPS du serveur) ou un message d'erreur lisible.
  static Future<({String url, String? error})> check(String input) async {
    final url = normalize(input);
    final dio = Dio(BaseOptions(
      baseUrl: url,
      connectTimeout: const Duration(seconds: 8),
      receiveTimeout: const Duration(seconds: 8),
    ));
    try {
      final res = await dio.get('/api/auth/me');
      return (url: _origin(res.realUri, url), error: null);
    } on DioException catch (e) {
      final res = e.response;
      // 401 attendu sans jeton : le serveur ComptaScan est bien joignable
      if (res?.statusCode == 401) return (url: _origin(res!.realUri, url), error: null);
      if (res != null) {
        return (url: url, error: 'Le serveur répond (${res.statusCode}) mais ce n\'est pas ComptaScan.');
      }
      return (
        url: url,
        error: 'Serveur injoignable. Vérifiez l\'adresse et la connexion Internet du téléphone.',
      );
    }
  }

  /// Le serveur redirige le HTTP vers le HTTPS : on garde l'adresse finale, sinon les
  /// requêtes POST (connexion, envoi de factures) échoueraient avec une erreur 308.
  static String _origin(Uri finalUri, String fallback) {
    if (finalUri.host.isEmpty) return fallback;
    final port = finalUri.hasPort && finalUri.port != 80 && finalUri.port != 443 ? ':${finalUri.port}' : '';
    return '${finalUri.scheme}://${finalUri.host}$port';
  }
}
