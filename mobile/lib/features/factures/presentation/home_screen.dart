import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/app_theme.dart';
import '../../auth/presentation/auth_controller.dart';
import '../../../shared/widgets/app_nav_bar.dart';
import '../../../shared/widgets/facture_card.dart';
import '../../../shared/widgets/empty_state.dart';
import '../../../shared/widgets/skeleton.dart';
import 'facture_controller.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  Future<void> _confirmLogout(BuildContext context, WidgetRef ref) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Se déconnecter ?'),
        content: const Text(
            'Vous devrez saisir à nouveau vos identifiants pour envoyer des pièces.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            style: TextButton.styleFrom(foregroundColor: AppTheme.dangerText),
            child: const Text('Se déconnecter'),
          ),
        ],
      ),
    );
    if (confirmed == true && context.mounted) {
      ref.read(authStateProvider.notifier).logout();
      context.go('/login');
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(authStateProvider);
    final factureListState = ref.watch(factureListControllerProvider);

    final factures = factureListState.factures;
    final validesCount = factures.where((f) => f.statut == 'VALIDEE').length;
    final enCoursCount = factures
        .where((f) =>
            f.statut == 'RECUE' ||
            f.statut == 'OCR_EN_COURS' ||
            f.statut == 'A_VALIDER')
        .length;
    final aCorrigerCount = factures
        .where((f) => f.statut == 'REJETEE' || f.statut == 'ECHEC_EXTRACTION')
        .length;

    final userEmail = authState.user?.email ?? '';
    final userPrenom = userEmail.split('@').first;

    return Scaffold(
      appBar: AppBar(
        titleSpacing: 20,
        title: Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                color: AppTheme.accent,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.document_scanner_rounded,
                  color: Colors.white, size: 18),
            ),
            const SizedBox(width: 10),
            const Text('ComptaScan'),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout_rounded, color: AppTheme.textMuted),
            onPressed: () => _confirmLogout(context, ref),
            tooltip: 'Se déconnecter',
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () =>
            ref.read(factureListControllerProvider.notifier).loadFactures(),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
          children: [
            // Salutation
            Text(
              userPrenom.isEmpty ? 'Bonjour' : 'Bonjour $userPrenom',
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            const SizedBox(height: 4),
            const Text(
              'Transmettez vos pièces à votre cabinet en quelques secondes.',
              style: TextStyle(fontSize: 14, color: AppTheme.textMuted),
            ),
            const SizedBox(height: 20),

            const _ScanHeroCard(),
            const SizedBox(height: 16),

            // Indicateurs
            Row(
              children: [
                Expanded(
                  child: _StatTile(
                    label: 'En cours',
                    value: enCoursCount,
                    icon: Icons.hourglass_top_rounded,
                    color: AppTheme.warningText,
                    background: AppTheme.warningLight,
                    loading: factureListState.isLoading,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _StatTile(
                    label: 'Validées',
                    value: validesCount,
                    icon: Icons.check_circle_rounded,
                    color: AppTheme.successText,
                    background: AppTheme.successLight,
                    loading: factureListState.isLoading,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _StatTile(
                    label: 'À reprendre',
                    value: aCorrigerCount,
                    icon: Icons.replay_rounded,
                    color: AppTheme.dangerText,
                    background: AppTheme.dangerLight,
                    loading: factureListState.isLoading,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 28),

            // Dernières pièces
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Dernières pièces',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                TextButton(
                  onPressed: () => context.go('/factures'),
                  child: const Text('Tout voir'),
                ),
              ],
            ),
            const SizedBox(height: 4),

            if (factureListState.isLoading)
              const FactureListSkeleton(count: 3)
            else if (factureListState.errorMessage != null)
              EmptyStateWidget(
                icon: Icons.cloud_off_rounded,
                title: 'Connexion impossible',
                description: factureListState.errorMessage!,
                action: OutlinedButton.icon(
                  onPressed: () => ref
                      .read(factureListControllerProvider.notifier)
                      .loadFactures(),
                  icon: const Icon(Icons.refresh_rounded),
                  label: const Text('Réessayer'),
                ),
              )
            else if (factures.isEmpty)
              EmptyStateWidget(
                icon: Icons.receipt_long_outlined,
                title: 'Aucune pièce pour le moment',
                description:
                    'Photographiez votre première facture : montants et TVA seront lus automatiquement.',
                action: ElevatedButton.icon(
                  onPressed: () => context.push('/scan'),
                  icon: const Icon(Icons.camera_alt_rounded),
                  label: const Text('Scanner ma première facture'),
                ),
              )
            else
              ...factures.take(4).map(
                    (f) => FactureCard(
                      facture: f,
                      onTap: () => context.push('/factures/${f.id}'),
                    ),
                  ),
          ],
        ),
      ),
      bottomNavigationBar: const AppNavBar(currentIndex: 0),
    );
  }
}

/// Carte d'action principale : numériser une facture.
class _ScanHeroCard extends StatelessWidget {
  const _ScanHeroCard();

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        gradient: AppTheme.inkGradient,
        borderRadius: BorderRadius.circular(AppTheme.radiusLg),
        boxShadow: [
          BoxShadow(
            color: AppTheme.ink.withValues(alpha: 0.25),
            blurRadius: 24,
            offset: const Offset(0, 12),
          ),
        ],
      ),
      clipBehavior: Clip.antiAlias,
      child: Stack(
        children: [
          // Cercles décoratifs
          Positioned(
            right: -60,
            top: -70,
            child: Container(
              width: 200,
              height: 200,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: Colors.white.withValues(alpha: 0.05),
                border: Border.all(color: Colors.white.withValues(alpha: 0.1)),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                            color: Colors.white.withValues(alpha: 0.18)),
                      ),
                      child: const Icon(
                        Icons.document_scanner_rounded,
                        color: AppTheme.accent,
                        size: 26,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 10, vertical: 5),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(100),
                      ),
                      child: const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.auto_awesome_rounded,
                              size: 13, color: AppTheme.accent),
                          SizedBox(width: 5),
                          Text(
                            'Lecture automatique',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 18),
                const Text(
                  'Numériser une facture',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 21,
                    fontWeight: FontWeight.w700,
                    letterSpacing: -0.3,
                  ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Photographiez un reçu ou une facture : fournisseur, montants et TVA sont extraits pour votre comptable.',
                  style: TextStyle(
                    color: AppTheme.onInkMuted,
                    fontSize: 14,
                    height: 1.45,
                  ),
                ),
                const SizedBox(height: 20),
                ElevatedButton.icon(
                  onPressed: () => context.push('/scan'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.white,
                    foregroundColor: AppTheme.primaryDark,
                  ),
                  icon: const Icon(Icons.camera_alt_rounded),
                  label: const Text('Prendre une photo'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _StatTile extends StatelessWidget {
  final String label;
  final int value;
  final IconData icon;
  final Color color;
  final Color background;
  final bool loading;

  const _StatTile({
    required this.label,
    required this.value,
    required this.icon,
    required this.color,
    required this.background,
    required this.loading,
  });

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: loading ? '$label : chargement' : '$label : $value',
      excludeSemantics: true,
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: AppTheme.surface,
          borderRadius: BorderRadius.circular(AppTheme.radiusMd),
          border: Border.all(color: AppTheme.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 30,
              height: 30,
              decoration: BoxDecoration(
                color: background,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Icon(icon, size: 17, color: color),
            ),
            const SizedBox(height: 12),
            if (loading)
              const SkeletonBox(width: 36, height: 26)
            else
              Text(
                '$value',
                style: const TextStyle(
                  fontSize: 22,
                  height: 1.2,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textMain,
                  fontFeatures: AppTheme.tabularFigures,
                ),
              ),
            const SizedBox(height: 2),
            Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w500,
                color: AppTheme.textMuted,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
