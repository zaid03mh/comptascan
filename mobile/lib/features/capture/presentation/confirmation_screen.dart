import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/app_theme.dart';
import 'upload_controller.dart';

class ConfirmationScreen extends ConsumerWidget {
  const ConfirmationScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      backgroundColor: AppTheme.surface,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 28.0, vertical: 24.0),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Spacer(),

              // Success Icon Circle
              Center(
                child: Container(
                  width: 90,
                  height: 90,
                  decoration: BoxDecoration(
                    color: AppTheme.successLight,
                    shape: BoxShape.circle,
                    boxShadow: [
                      BoxShadow(
                        color: AppTheme.success.withValues(alpha: 0.2),
                        blurRadius: 20,
                        offset: const Offset(0, 10),
                      ),
                    ],
                  ),
                  child: const Icon(
                    Icons.check_circle_rounded,
                    color: AppTheme.success,
                    size: 54,
                  ),
                ),
              ),
              const SizedBox(height: 32),

              // Title
              const Text(
                'Pièce transmise !',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.w800,
                  color: AppTheme.secondary,
                  letterSpacing: -0.5,
                ),
              ),
              const SizedBox(height: 12),

              // Description
              const Text(
                'Votre document a bien été envoyé à votre cabinet comptable.\nL\'analyse automatique par OCR et le contrôle sont en cours.',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 14,
                  color: AppTheme.textMuted,
                  height: 1.5,
                ),
              ),

              const Spacer(),

              // Primary Action: Scan another
              ElevatedButton.icon(
                onPressed: () {
                  ref.read(uploadControllerProvider.notifier).reset();
                  context.go('/scan');
                },
                icon: const Icon(Icons.document_scanner_rounded),
                label: const Text('Scanner une autre pièce'),
              ),
              const SizedBox(height: 12),

              // Secondary Action: View history
              OutlinedButton(
                onPressed: () {
                  ref.read(uploadControllerProvider.notifier).reset();
                  context.go('/factures');
                },
                child: const Text('Voir mes justificatifs'),
              ),
              const SizedBox(height: 16),
            ],
          ),
        ),
      ),
    );
  }
}
