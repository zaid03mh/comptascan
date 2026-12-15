import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/app_theme.dart';
import '../../../shared/widgets/app_nav_bar.dart';
import '../../../shared/widgets/facture_card.dart';
import '../../../shared/widgets/empty_state.dart';
import '../../../shared/widgets/skeleton.dart';
import 'facture_controller.dart';

class FactureListScreen extends ConsumerStatefulWidget {
  const FactureListScreen({super.key});

  @override
  ConsumerState<FactureListScreen> createState() => _FactureListScreenState();
}

class _FactureListScreenState extends ConsumerState<FactureListScreen> {
  final _searchController = TextEditingController();

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final listState = ref.watch(factureListControllerProvider);
    final factures = listState.filteredFactures;
    final currentFilter = listState.filterStatus ?? 'TOUS';

    return Scaffold(
      backgroundColor: AppTheme.background,
      // Onglet de la barre de navigation : pas de bouton retour.
      appBar: AppBar(
        titleSpacing: 20,
        title: const Text('Historique'),
      ),
      body: SafeArea(
        child: Column(
          children: [
            // Search Bar & Filter chips container
            Container(
              decoration: const BoxDecoration(
                color: AppTheme.background,
                border: Border(bottom: BorderSide(color: AppTheme.border)),
              ),
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
              child: Column(
                children: [
                  // Search Input
                  TextField(
                    controller: _searchController,
                    onChanged: (val) {
                      ref
                          .read(factureListControllerProvider.notifier)
                          .setSearchQuery(val);
                    },
                    decoration: InputDecoration(
                      hintText: 'Rechercher un fournisseur, un fichier…',
                      prefixIcon:
                          const Icon(Icons.search, color: AppTheme.textMuted),
                      suffixIcon: _searchController.text.isNotEmpty
                          ? IconButton(
                              tooltip: 'Effacer la recherche',
                              icon: const Icon(Icons.clear,
                                  color: AppTheme.textMuted),
                              onPressed: () {
                                _searchController.clear();
                                ref
                                    .read(
                                        factureListControllerProvider.notifier)
                                    .setSearchQuery('');
                              },
                            )
                          : null,
                      contentPadding: const EdgeInsets.symmetric(vertical: 12),
                    ),
                  ),
                  const SizedBox(height: 4),

                  // Filter Chips
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      children: [
                        _FilterChip(
                          label: 'Toutes (${listState.factures.length})',
                          isSelected: currentFilter == 'TOUS',
                          onTap: () => ref
                              .read(factureListControllerProvider.notifier)
                              .setFilterStatus('TOUS'),
                        ),
                        const SizedBox(width: 8),
                        _FilterChip(
                          label: 'En cours',
                          isSelected: currentFilter == 'A_VALIDER' ||
                              currentFilter == 'RECUE',
                          onTap: () => ref
                              .read(factureListControllerProvider.notifier)
                              .setFilterStatus('A_VALIDER'),
                        ),
                        const SizedBox(width: 8),
                        _FilterChip(
                          label: 'Validées',
                          isSelected: currentFilter == 'VALIDEE',
                          onTap: () => ref
                              .read(factureListControllerProvider.notifier)
                              .setFilterStatus('VALIDEE'),
                        ),
                        const SizedBox(width: 8),
                        _FilterChip(
                          label: 'Rejetées',
                          isSelected: currentFilter == 'REJETEE',
                          onTap: () => ref
                              .read(factureListControllerProvider.notifier)
                              .setFilterStatus('REJETEE'),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),

            // Factures list
            Expanded(
              child: RefreshIndicator(
                onRefresh: () => ref
                    .read(factureListControllerProvider.notifier)
                    .loadFactures(),
                child: listState.isLoading
                    ? const SingleChildScrollView(
                        physics: AlwaysScrollableScrollPhysics(),
                        child: FactureListSkeleton(
                          count: 6,
                          padding: EdgeInsets.all(16),
                        ),
                      )
                    : listState.errorMessage != null
                        ? _Scrollable(child: EmptyStateWidget(
                            icon: Icons.error_outline,
                            title: 'Erreur de chargement',
                            description: listState.errorMessage!,
                            action: ElevatedButton(
                              onPressed: () => ref
                                  .read(factureListControllerProvider.notifier)
                                  .loadFactures(),
                              child: const Text('Réessayer'),
                            ),
                          ))
                        : factures.isEmpty
                            ? _Scrollable(child: EmptyStateWidget(
                                icon: Icons.filter_alt_off,
                                title: 'Aucune pièce correspondante',
                                description:
                                    'Aucun document ne correspond à vos filtres actuels.',
                                action: OutlinedButton(
                                  onPressed: () {
                                    _searchController.clear();
                                    ref
                                        .read(factureListControllerProvider
                                            .notifier)
                                        .setSearchQuery('');
                                    ref
                                        .read(factureListControllerProvider
                                            .notifier)
                                        .setFilterStatus('TOUS');
                                  },
                                  child:
                                      const Text('Réinitialiser les filtres'),
                                ),
                              ))
                            : ListView.builder(
                                physics: const AlwaysScrollableScrollPhysics(),
                                // Marge basse : le bouton Scanner ne masque pas la dernière carte
                                padding:
                                    const EdgeInsets.fromLTRB(16, 16, 16, 96),
                                itemCount: factures.length,
                                itemBuilder: (context, index) {
                                  final f = factures[index];
                                  return FactureCard(
                                    facture: f,
                                    onTap: () =>
                                        context.push('/factures/${f.id}'),
                                  );
                                },
                              ),
              ),
            ),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/scan'),
        backgroundColor: AppTheme.ink,
        foregroundColor: Colors.white,
        elevation: 2,
        icon: const Icon(Icons.document_scanner_rounded),
        label: const Text('Scanner',
            style: TextStyle(fontWeight: FontWeight.w600)),
      ),
      bottomNavigationBar: const AppNavBar(currentIndex: 1),
    );
  }
}

/// Rend un état vide ou d'erreur défilable, pour que « tirer pour actualiser » marche.
class _Scrollable extends StatelessWidget {
  final Widget child;

  const _Scrollable({required this.child});

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) => SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: constraints.maxHeight),
          child: child,
        ),
      ),
    );
  }
}

/// Filtre de statut : puce accessible (cible tactile 48 px, état sélectionné annoncé).
class _FilterChip extends StatelessWidget {
  final String label;
  final bool isSelected;
  final VoidCallback onTap;

  const _FilterChip({
    required this.label,
    required this.isSelected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ChoiceChip(
      label: Text(label),
      selected: isSelected,
      onSelected: (_) => onTap(),
      showCheckmark: false,
      materialTapTargetSize: MaterialTapTargetSize.padded,
      selectedColor: AppTheme.ink,
      backgroundColor: AppTheme.surface,
      side: BorderSide(color: isSelected ? AppTheme.ink : AppTheme.border),
      labelStyle: TextStyle(
        color: isSelected ? Colors.white : AppTheme.textMuted,
        fontSize: 13,
        fontWeight: isSelected ? FontWeight.w600 : FontWeight.w500,
      ),
    );
  }
}
