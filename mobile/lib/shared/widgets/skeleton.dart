import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';

/// Bloc de squelette animé (pulsation douce). L'animation est coupée quand
/// le système demande de réduire les animations.
class SkeletonBox extends StatefulWidget {
  final double width;
  final double height;
  final double radius;

  const SkeletonBox({
    super.key,
    this.width = double.infinity,
    required this.height,
    this.radius = 8,
  });

  @override
  State<SkeletonBox> createState() => _SkeletonBoxState();
}

class _SkeletonBoxState extends State<SkeletonBox>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1100),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.of(context).disableAnimations) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat(reverse: true);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, _) => Container(
        width: widget.width,
        height: widget.height,
        decoration: BoxDecoration(
          color: Color.lerp(
            AppTheme.surfaceMuted,
            AppTheme.border,
            _controller.value,
          ),
          borderRadius: BorderRadius.circular(widget.radius),
        ),
      ),
    );
  }
}

/// Squelette d'une carte de facture : réserve la place pendant le chargement.
class FactureCardSkeleton extends StatelessWidget {
  const FactureCardSkeleton({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(AppTheme.radiusMd),
        border: Border.all(color: AppTheme.border),
      ),
      child: const Row(
        children: [
          SkeletonBox(width: 44, height: 44, radius: 12),
          SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SkeletonBox(width: 140, height: 14),
                SizedBox(height: 8),
                SkeletonBox(width: 90, height: 12),
              ],
            ),
          ),
          SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              SkeletonBox(width: 80, height: 14),
              SizedBox(height: 8),
              SkeletonBox(width: 64, height: 20, radius: 100),
            ],
          ),
        ],
      ),
    );
  }
}

/// Liste de squelettes, annoncée aux lecteurs d'écran comme un chargement.
class FactureListSkeleton extends StatelessWidget {
  final int count;
  final EdgeInsetsGeometry padding;

  const FactureListSkeleton({
    super.key,
    this.count = 4,
    this.padding = EdgeInsets.zero,
  });

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: 'Chargement des pièces',
      liveRegion: true,
      child: ExcludeSemantics(
        child: Padding(
          padding: padding,
          child: Column(
            children: List.generate(count, (_) => const FactureCardSkeleton()),
          ),
        ),
      ),
    );
  }
}
