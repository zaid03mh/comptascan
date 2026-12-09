import 'dart:async';
import '../network/dio_client.dart';

class FCMService {
  final DioClient _dioClient;
  bool _initialized = false;

  FCMService(this._dioClient);

  Future<void> init() async {
    if (_initialized) return;
    _initialized = true;
    // En production, FirebaseMessaging.instance.getToken()
    // et enregistrement auprès de notification-service /api/notifications/devices
  }

  Future<void> registerDeviceToken(String fcmToken, String platform) async {
    try {
      await _dioClient.dio.post(
        '/api/notifications/devices',
        data: {
          'token': fcmToken,
          'platform': platform,
        },
      );
    } catch (_) {
      // Ignorer si le service est injoignable hors-ligne
    }
  }
}
