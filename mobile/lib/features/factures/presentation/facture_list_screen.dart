import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/app_theme.dart';
import '../domain/facture.dart';
import '../../../shared/widgets/facture_card.dart';
import '../../../shared/widgets/empty_state.dart';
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
      appBar: AppBar(
        title: const Text('Historique des justificatifs'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => context.go('/home'),
        ),
      ),
      body: SafeArea(
        child: Column(
          children: [
            // Search Bar & Filter chips container
            Container(
              color: AppTheme.surface,
              padding:
                  const EdgeInsets.symmetric(horizontal: 16.0, vertical: 12.0),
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
                      hintText: 'Rechercher un fournisseur, fichier...',
                      prefixIcon:
                          const Icon(Icons.search, color: AppTheme.textMuted),
                      suffixIcon: _searchController.text.isNotEmpty
                          ? IconButton(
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
                      contentPadding: const EdgeInsets.symmetric(vertical: 10),
                    ),
                  ),
                  const SizedBox(height: 12),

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
                    ? const Center(child: CircularProgressIndicator())
                    : listState.errorMessage != null
                        ? EmptyStateWidget(
                            icon: Icons.error_outline,
                            title: 'Erreur de chargement',
                            description: listState.errorMessage!,
                            action: ElevatedButton(
                              onPressed: () => ref
                                  .read(factureListControllerProvider.notifier)
                                  .loadFactures(),
                              child: const Text('Réessayer'),
                            ),
                          )
                        : factures.isEmpty
                            ? EmptyStateWidget(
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
                              )
                            : ListView.builder(
                                padding: const EdgeInsets.all(16.0),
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
        backgroundColor: AppTheme.primary,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.document_scanner_rounded),
        label: const Text('Scanner'),
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: 1,
        selectedItemColor: AppTheme.primary,
        unselectedItemColor: AppTheme.textMuted,
        onTap: (index) {
          if (index == 0) {
            context.go('/home');
          }
        },
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.home_filled),
            label: 'Accueil',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history_rounded),
            label: 'Historique',
          ),
        ],
      ),
    );
  }
}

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
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
        decoration: BoxDecoration(
          color: isSelected ? AppTheme.primary : AppTheme.surface,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: isSelected ? AppTheme.primary : AppTheme.border,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            color: isSelected ? Colors.white : AppTheme.textMuted,
            fontSize: 12,
            fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
          ),
        ),
      ),
    );
  }
}
