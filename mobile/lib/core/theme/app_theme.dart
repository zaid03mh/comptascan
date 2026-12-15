import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Système de design ComptaScan (aligné sur le web) :
/// neutres chauds, action noir encre, accent orange, typographie IBM Plex Sans,
/// contrastes texte >= 4.5:1, cibles tactiles >= 48 px.
class AppTheme {
  // Action principale : noir encre (17:1 sur blanc)
  static const Color primary = Color(0xFF18181B);
  static const Color primaryDark = Color(0xFF09090B);
  static const Color primaryLight = Color(0xFFF4F4F5);
  static const Color primaryBorder = Color(0xFFE4E4E7);

  // Accent de marque : orange (texte sur blanc : utiliser accentText, 5.2:1)
  static const Color accent = Color(0xFFF97316);
  static const Color accentText = Color(0xFFC2410C);
  static const Color accentLight = Color(0xFFFFF4EB);
  static const Color accentBorder = Color(0xFFFED7AA);

  // Information (statut « Reçue »)
  static const Color infoText = Color(0xFF1D4ED8);
  static const Color infoLight = Color(0xFFEFF6FF);

  // Encre : en-têtes forts, cartes héros
  static const Color secondary = Color(0xFF18181B);
  static const Color ink = Color(0xFF18181B);
  static const Color inkSoft = Color(0xFF27272A);
  static const Color onInkMuted = Color(0xFFA1A1AA);

  // Surfaces
  static const Color background = Color(0xFFF7F7F5);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color surfaceMuted = Color(0xFFF1F1EE);

  // Statuts (texte foncé lisible sur fond clair)
  static const Color success = Color(0xFF15803D);
  static const Color successText = Color(0xFF166534);
  static const Color successLight = Color(0xFFF0FDF4);
  static const Color warning = Color(0xFFB45309);
  static const Color warningText = Color(0xFF92400E);
  static const Color warningLight = Color(0xFFFFFBEB);
  static const Color danger = Color(0xFFDC2626);
  static const Color dangerText = Color(0xFFB91C1C);
  static const Color dangerLight = Color(0xFFFEF2F2);
  static const Color processing = Color(0xFF6D28D9);
  static const Color processingLight = Color(0xFFF5F3FF);

  // Texte et bordures
  static const Color textMain = Color(0xFF18181B);
  static const Color textMuted = Color(0xFF52525B);
  static const Color textSubtle = Color(0xFF71717A);
  static const Color border = Color(0xFFE7E5E4);
  static const Color borderStrong = Color(0xFFD6D3D1);

  // Rayons
  static const double radiusSm = 10;
  static const double radiusMd = 16;
  static const double radiusLg = 20;

  /// Dégradé des cartes héros (accueil, confirmation)
  static const LinearGradient inkGradient = LinearGradient(
    colors: [Color(0xFF18181B), Color(0xFF27272A), Color(0xFF3B2A1E)],
    stops: [0, 0.55, 1],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  /// Ombre douce teintée encre (jamais noir pur)
  static List<BoxShadow> get softShadow => [
        BoxShadow(
          color: ink.withValues(alpha: 0.06),
          blurRadius: 16,
          offset: const Offset(0, 6),
        ),
      ];

  /// Chiffres alignés pour les montants
  static const List<FontFeature> tabularFigures = [FontFeature.tabularFigures()];

  static ThemeData get lightTheme {
    final base = ThemeData(useMaterial3: true, brightness: Brightness.light);
    final textTheme = GoogleFonts.ibmPlexSansTextTheme(base.textTheme).apply(
      bodyColor: textMain,
      displayColor: textMain,
    );

    final colorScheme = ColorScheme.fromSeed(
      seedColor: primary,
      primary: primary,
      onPrimary: Colors.white,
      primaryContainer: primaryLight,
      onPrimaryContainer: primaryDark,
      secondary: ink,
      onSecondary: Colors.white,
      surface: surface,
      onSurface: textMain,
      onSurfaceVariant: textMuted,
      error: danger,
      outline: borderStrong,
      outlineVariant: border,
    );

    final roundedSm = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(radiusSm),
    );

    return base.copyWith(
      colorScheme: colorScheme,
      scaffoldBackgroundColor: background,
      textTheme: textTheme.copyWith(
        headlineSmall: textTheme.headlineSmall?.copyWith(
          fontWeight: FontWeight.w700,
          letterSpacing: -0.4,
        ),
        titleLarge: textTheme.titleLarge?.copyWith(
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
        ),
        titleMedium: textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
        bodyMedium: textTheme.bodyMedium?.copyWith(height: 1.45),
      ),
      splashFactory: InkSparkle.splashFactory,
      // Android : transition « fade forwards » ; iOS garde sa transition native.
      pageTransitionsTheme: const PageTransitionsTheme(
        builders: {
          TargetPlatform.android: FadeForwardsPageTransitionsBuilder(),
        },
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: background,
        surfaceTintColor: Colors.transparent,
        foregroundColor: textMain,
        elevation: 0,
        scrolledUnderElevation: 0.5,
        centerTitle: false,
        titleTextStyle: GoogleFonts.ibmPlexSans(
          color: textMain,
          fontSize: 18,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
        ),
        iconTheme: const IconThemeData(color: textMain),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: primary,
          foregroundColor: Colors.white,
          disabledBackgroundColor: borderStrong,
          elevation: 0,
          minimumSize: const Size.fromHeight(52),
          shape: roundedSm,
          textStyle: GoogleFonts.ibmPlexSans(
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: primary,
          foregroundColor: Colors.white,
          minimumSize: const Size.fromHeight(52),
          shape: roundedSm,
          textStyle: GoogleFonts.ibmPlexSans(
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: textMain,
          backgroundColor: surface,
          side: const BorderSide(color: borderStrong),
          minimumSize: const Size.fromHeight(52),
          shape: roundedSm,
          textStyle: GoogleFonts.ibmPlexSans(
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: primary,
          minimumSize: const Size(48, 48),
          textStyle: GoogleFonts.ibmPlexSans(
            fontSize: 14,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: const BorderSide(color: borderStrong),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: const BorderSide(color: borderStrong),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: const BorderSide(color: primary, width: 2),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: const BorderSide(color: danger),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: const BorderSide(color: danger, width: 2),
        ),
        labelStyle: const TextStyle(color: textMuted),
        floatingLabelStyle: const TextStyle(color: primary),
        hintStyle: const TextStyle(color: textSubtle, fontSize: 15),
        prefixIconColor: textSubtle,
        errorStyle: const TextStyle(color: dangerText, fontSize: 13),
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radiusMd),
          side: const BorderSide(color: border),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        height: 68,
        indicatorColor: surfaceMuted,
        indicatorShape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radiusSm),
        ),
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return GoogleFonts.ibmPlexSans(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            color: selected ? primaryDark : textMuted,
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return IconThemeData(color: selected ? primaryDark : textMuted);
        }),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: ink,
        contentTextStyle: GoogleFonts.ibmPlexSans(
          color: Colors.white,
          fontSize: 14,
          fontWeight: FontWeight.w500,
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radiusSm),
        ),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radiusLg),
        ),
        titleTextStyle: GoogleFonts.ibmPlexSans(
          color: textMain,
          fontSize: 18,
          fontWeight: FontWeight.w700,
        ),
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: surface,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(radiusLg)),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: surface,
        selectedColor: ink,
        side: const BorderSide(color: border),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(100),
        ),
        labelStyle: GoogleFonts.ibmPlexSans(
          fontSize: 13,
          fontWeight: FontWeight.w600,
          color: textMuted,
        ),
      ),
      dividerTheme: const DividerThemeData(color: border, thickness: 1),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: accent,
        linearTrackColor: surfaceMuted,
      ),
    );
  }
}
