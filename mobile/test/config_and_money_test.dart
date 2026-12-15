import 'package:comptascan_mobile/core/config/server_config.dart';
import 'package:comptascan_mobile/core/utils/money.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';

void main() {
  group('ServerConfig.normalize', () {
    test('un serveur en ligne passe en HTTPS (le HTTP est redirigé en 308)', () {
      expect(ServerConfig.normalize('203.0.113.10.sslip.io'), 'https://203.0.113.10.sslip.io');
      expect(ServerConfig.normalize('https://exemple.ma/'), 'https://exemple.ma');
    });

    test('un PC du réseau local reste en HTTP', () {
      expect(ServerConfig.normalize('192.168.1.20'), 'http://192.168.1.20');
      expect(ServerConfig.normalize('10.0.2.2:8080'), 'http://10.0.2.2:8080');
      expect(ServerConfig.normalize('localhost'), 'http://localhost');
    });
  });

  group('formatMontant', () {
    setUpAll(() => initializeDateFormatting('fr_FR'));

    test('affiche les dirhams en DH, MAD par défaut', () {
      expect(formatMontant(1234.5, 'MAD'), contains('DH'));
      expect(formatMontant(1234.5, null), contains('DH'));
      expect(formatMontant(1234.5, 'MAD'), contains('234,50'));
    });

    test('garde le symbole des autres devises et un tiret sans montant', () {
      expect(formatMontant(10, 'EUR'), contains('€'));
      expect(formatMontant(null, 'MAD'), '-');
    });
  });
}
