import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../../../core/theme/app_theme.dart';
import '../domain/facture.dart';
import '../../../shared/widgets/status_badge.dart';
import 'facture_controller.dart';

class FactureDetailScreen extends ConsumerWidget {
  final String factureId;

  const FactureDetailScreen({super.key, required this.factureId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final factureAsync = ref.watch(factureDetailProvider(factureId));
    final imageAsync = ref.watch(factureImageProvider(factureId));

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('Détail du justificatif'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => context.pop(),
        ),
      ),
      body: factureAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, stack) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 48, color: AppTheme.danger),
              const SizedBox(height: 16),
              const Text('Impossible de charger le détail de la pièce.'),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () => ref.refresh(factureDetailProvider(factureId)),
                child: const Text('Réessayer'),
              ),
            ],
          ),
        ),
        data: (facture) {
          final ext = facture.extraction;
          final dateFormat = DateFormat('dd/MM/yyyy HH:mm', 'fr_FR');
          final formattedReception = dateFormat.format(facture.dateReception);

          final ttcFormat = NumberFormat.currency(
            locale: 'fr_FR',
            symbol: ext?.devise == 'EUR' ? '€' : ext?.devise ?? '€',
          );

          return SingleChildScrollView(
            padding: const EdgeInsets.all(20.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Header Card with Status & Supplier
                Container(
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: AppTheme.surface,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.border),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              ext?.fournisseur ?? facture.nomFichierOriginal,
                              style: const TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.w800,
                                color: AppTheme.secondary,
                              ),
                            ),
                          ),
                          StatusBadge(status: facture.statut),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Reçu le $formattedReception',
                        style: const TextStyle(
                            fontSize: 12, color: AppTheme.textMuted),
                      ),
                      if (facture.commentaireRejet != null) ...[
                        const SizedBox(height: 14),
                        Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: AppTheme.dangerLight,
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(
                                color: AppTheme.danger.withValues(alpha: 0.3)),
                          ),
                          child: Row(
                            children: [
                              const Icon(Icons.info_outline,
                                  color: AppTheme.danger, size: 18),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Motif du rejet : ${facture.commentaireRejet}',
                                  style: const TextStyle(
                                      color: AppTheme.danger,
                                      fontSize: 12,
                                      fontWeight: FontWeight.w500),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 20),

                // Processing Timeline
                Container(
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: AppTheme.surface,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.border),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Étape de traitement',
                        style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.textMain),
                      ),
                      const SizedBox(height: 16),
                      _TimelineStep(
                        title: '1. Document téléversé',
                        isCompleted: true,
                        isLast: false,
                      ),
                      _TimelineStep(
                        title: '2. Lecture OCR & Analyse IA',
                        isCompleted: facture.statut != 'RECUE',
                        isLast: false,
                      ),
                      _TimelineStep(
                        title: '3. Contrôle & Validation comptable',
                        isCompleted: facture.statut == 'VALIDEE',
                        isLast: true,
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 20),

                // Extracted Totals
                Container(
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: AppTheme.surface,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.border),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Montants extraits',
                        style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.textMain),
                      ),
                      const SizedBox(height: 14),
                      _AmountRow(
                          label: 'Total HT',
                          value: ext?.montantHt != null
                              ? ttcFormat.format(ext!.montantHt)
                              : '-'),
                      const Divider(height: 20, color: AppTheme.border),
                      _AmountRow(
                          label: 'Montant TVA',
                          value: ext?.montantTva != null
                              ? ttcFormat.format(ext!.montantTva)
                              : '-'),
                      const Divider(height: 20, color: AppTheme.border),
                      _AmountRow(
                        label: 'Total TTC',
                        value: ext?.montantTtc != null
                            ? ttcFormat.format(ext!.montantTtc)
                            : '-',
                        isBold: true,
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 20),

                // Original Image View Box
                Container(
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: AppTheme.surface,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.border),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Aperçu du justificatif',
                        style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.textMain),
                      ),
                      const SizedBox(height: 14),
                      Container(
                        height: 220,
                        width: double.infinity,
                        decoration: BoxDecoration(
                          color: Colors.black12,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: AppTheme.border),
                        ),
                        clipBehavior: Clip.antiAlias,
                        child: imageAsync.when(
                          loading: () =>
                              const Center(child: CircularProgressIndicator()),
                          error: (_, __) => const _ImagePlaceholder(),
                          data: (bytes) => bytes.isEmpty
                              ? const _ImagePlaceholder()
                              : Image.memory(
                                  bytes,
                                  fit: BoxFit.cover,
                                  errorBuilder: (_, __, ___) =>
                                      const _ImagePlaceholder(),
                                ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 24),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _AmountRow extends StatelessWidget {
  final String label;
  final String value;
  final bool isBold;

  const _AmountRow({
    required this.label,
    required this.value,
    this.isBold = false,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: isBold ? 15 : 13,
            fontWeight: isBold ? FontWeight.w700 : FontWeight.w500,
            color: isBold ? AppTheme.textMain : AppTheme.textMuted,
          ),
        ),
        Text(
          value,
          style: TextStyle(
            fontSize: isBold ? 17 : 14,
            fontWeight: isBold ? FontWeight.w800 : FontWeight.w600,
            color: isBold ? AppTheme.primary : AppTheme.textMain,
          ),
        ),
      ],
    );
  }
}

class _TimelineStep extends StatelessWidget {
  final String title;
  final bool isCompleted;
  final bool isLast;

  const _TimelineStep({
    required this.title,
    required this.isCompleted,
    required this.isLast,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Column(
          children: [
            Container(
              width: 22,
              height: 22,
              decoration: BoxDecoration(
                color: isCompleted ? AppTheme.success : AppTheme.border,
                shape: BoxShape.circle,
              ),
              child: Icon(
                isCompleted ? Icons.check : Icons.circle,
                size: isCompleted ? 14 : 8,
                color: Colors.white,
              ),
            ),
            if (!isLast)
              Container(
                width: 2,
                height: 26,
                color: isCompleted ? AppTheme.success : AppTheme.border,
              ),
          ],
        ),
        const SizedBox(width: 12),
        Padding(
          padding: const EdgeInsets.only(top: 2.0),
          child: Text(
            title,
            style: TextStyle(
              fontSize: 13,
              fontWeight: isCompleted ? FontWeight.w600 : FontWeight.w400,
              color: isCompleted ? AppTheme.textMain : AppTheme.textMuted,
            ),
          ),
        ),
      ],
    );
  }
}

class _ImagePlaceholder extends StatelessWidget {
  const _ImagePlaceholder();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.image_outlined, size: 40, color: AppTheme.textMuted),
          SizedBox(height: 8),
          Text(
            'Aperçu indisponible',
            style: TextStyle(color: AppTheme.textMuted, fontSize: 13),
          ),
        ],
      ),
    );
  }
}
