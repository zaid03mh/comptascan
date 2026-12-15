import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';

/// Apparence d'un statut de facture : libellé + couleurs du thème.
class StatusStyle {
  final String label;
  final Color background;
  final Color foreground;
  final IconData icon;

  const StatusStyle(this.label, this.background, this.foreground, this.icon);

  static StatusStyle of(String status) {
    switch (status.toUpperCase()) {
      case 'VALIDEE':
        return const StatusStyle('Validée', AppTheme.successLight,
            AppTheme.successText, Icons.check_circle_rounded);
      case 'A_VALIDER':
        return const StatusStyle('À valider', AppTheme.warningLight,
            AppTheme.warningText, Icons.schedule_rounded);
      case 'RECUE':
        return const StatusStyle('Reçue', AppTheme.infoLight,
            AppTheme.infoText, Icons.inbox_rounded);
      case 'OCR_EN_COURS':
        return const StatusStyle('Lecture en cours', AppTheme.processingLight,
            AppTheme.processing, Icons.auto_awesome_rounded);
      case 'REJETEE':
        return const StatusStyle('Rejetée', AppTheme.dangerLight,
            AppTheme.dangerText, Icons.cancel_rounded);
      case 'ECHEC_EXTRACTION':
        return const StatusStyle('Lecture impossible', AppTheme.dangerLight,
            AppTheme.dangerText, Icons.error_rounded);
      default:
        return StatusStyle(status, AppTheme.surfaceMuted, AppTheme.textMuted,
            Icons.help_outline_rounded);
    }
  }
}

/// Pastille de statut : icône + texte (la couleur n'est jamais le seul indice).
class StatusBadge extends StatelessWidget {
  final String status;

  const StatusBadge({super.key, required this.status});

  @override
  Widget build(BuildContext context) {
    final style = StatusStyle.of(status);

    return Semantics(
      label: 'Statut : ${style.label}',
      excludeSemantics: true,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: style.background,
          borderRadius: BorderRadius.circular(100),
          border: Border.all(color: style.foreground.withValues(alpha: 0.18)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(style.icon, size: 13, color: style.foreground),
            const SizedBox(width: 4),
            Text(
              style.label,
              style: TextStyle(
                color: style.foreground,
                fontSize: 12,
                fontWeight: FontWeight.w600,
                height: 1.1,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
