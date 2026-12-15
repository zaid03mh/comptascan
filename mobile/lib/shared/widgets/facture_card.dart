import '../../core/utils/money.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/theme/app_theme.dart';
import '../../features/factures/domain/facture.dart';
import 'status_badge.dart';

class FactureCard extends StatelessWidget {
  final Facture facture;
  final VoidCallback onTap;

  const FactureCard({
    super.key,
    required this.facture,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('d MMM yyyy', 'fr_FR');
    final formattedDate = dateFormat.format(facture.dateReception);

    final montant = facture.extraction?.montantTtc;
    final formattedMontant = formatMontant(montant, facture.extraction?.devise);

    final title = facture.extraction?.fournisseur ?? facture.nomFichierOriginal;
    final status = StatusStyle.of(facture.statut);

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Semantics(
        button: true,
        label: '$title, $formattedMontant, ${status.label}, reçue le $formattedDate',
        excludeSemantics: true,
        child: Material(
          color: AppTheme.surface,
          borderRadius: BorderRadius.circular(AppTheme.radiusMd),
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(AppTheme.radiusMd),
            child: Ink(
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(AppTheme.radiusMd),
                border: Border.all(color: AppTheme.border),
              ),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Row(
                  children: [
                    // Icône teintée selon le statut
                    Container(
                      width: 44,
                      height: 44,
                      decoration: BoxDecoration(
                        color: status.background,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(
                        Icons.receipt_long_rounded,
                        color: status.foreground,
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 14),

                    // Fournisseur et date
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            title,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontWeight: FontWeight.w600,
                              fontSize: 15,
                              color: AppTheme.textMain,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            formattedDate,
                            style: const TextStyle(
                              fontSize: 13,
                              color: AppTheme.textSubtle,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),

                    // Montant et statut
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          formattedMontant,
                          style: const TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 15,
                            color: AppTheme.textMain,
                            fontFeatures: AppTheme.tabularFigures,
                          ),
                        ),
                        const SizedBox(height: 6),
                        StatusBadge(status: facture.statut),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
