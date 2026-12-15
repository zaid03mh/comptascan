import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'app.dart';
import 'core/config/server_config.dart';
import 'core/storage/secure_storage.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Noms de mois en français pour DateFormat(..., 'fr_FR') (cartes et détail des factures)
  await initializeDateFormatting('fr_FR');

  // Adresse du serveur enregistrée sur le téléphone (sinon celle de l'APK)
  await ServerConfig.load(SecureStorageService());

  // Fixer l'orientation portrait pour l'application mobile
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  // Style de la barre d'état système
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
    ),
  );

  runApp(
    const ProviderScope(
      child: ComptaScanApp(),
    ),
  );
}
