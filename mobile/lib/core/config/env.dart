class Env {
  // En émulateur Android, utiliser 10.0.2.2 ; en iOS ou web, localhost.
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2',
  );

  static const String wsUrl = String.fromEnvironment(
    'WS_URL',
    defaultValue: 'ws://10.0.2.2:8006/ws',
  );

  static const int connectTimeout = 15000; // ms
  static const int receiveTimeout = 15000; // ms
}

