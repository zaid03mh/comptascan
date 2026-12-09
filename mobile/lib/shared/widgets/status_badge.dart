import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';

class StatusBadge extends StatelessWidget {
  final String status;

  const StatusBadge({super.key, required this.status});

  @override
  Widget build(BuildContext context) {
    Color bg;
    Color fg;
    String label;

    switch (status.toUpperCase()) {
      case 'VALIDEE':
        bg = AppTheme.successLight;
        fg = const Color(0xFF065F46);
        label = 'Validée';
        break;
      case 'A_VALIDER':
        bg = AppTheme.warningLight;
        fg = const Color(0xFF92400E);
        label = 'À valider';
        break;
      case 'RECUE':
        bg = const Color(0xFFEFF6FF);
        fg = AppTheme.primary;
        label = 'Reçue';
        break;
      case 'OCR_EN_COURS':
        bg = const Color(0xFFF5F3FF);
        fg = const Color(0xFF5B21B6);
        label = 'OCR en cours';
        break;
      case 'REJETEE':
        bg = AppTheme.dangerLight;
        fg = const Color(0xFF991B1B);
        label = 'Rejetée';
        break;
      case 'ECHEC_EXTRACTION':
        bg = AppTheme.dangerLight;
        fg = const Color(0xFF991B1B);
        label = 'Échec IA';
        break;
      default:
        bg = const Color(0xFFF1F5F9);
        fg = AppTheme.textMuted;
        label = status;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(100),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 6,
            height: 6,
            decoration: BoxDecoration(
              color: fg,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 6),
          Text(
            label,
            style: TextStyle(
              color: fg,
              fontSize: 11,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.2,
            ),
          ),
        ],
      ),
    );
  }
}
