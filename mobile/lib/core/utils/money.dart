import 'package:intl/intl.dart';

/// Montant au format marocain : « 1 234,50 DH » (MAD par défaut), autre devise : son symbole.
String formatMontant(double? montant, String? devise) {
  if (montant == null) return '-';
  final code = (devise == null || devise.trim().isEmpty) ? 'MAD' : devise.trim().toUpperCase();
  const symboles = {'MAD': 'DH', 'EUR': '€', 'USD': r'$'};
  return NumberFormat.currency(locale: 'fr_FR', symbol: symboles[code] ?? code).format(montant);
}
