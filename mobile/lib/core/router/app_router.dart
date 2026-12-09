import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../features/auth/presentation/auth_controller.dart';
import '../../features/auth/presentation/login_screen.dart';
import '../../features/capture/presentation/camera_screen.dart';
import '../../features/capture/presentation/preview_screen.dart';
import '../../features/capture/presentation/confirmation_screen.dart';
import '../../features/factures/presentation/home_screen.dart';
import '../../features/factures/presentation/facture_list_screen.dart';
import '../../features/factures/presentation/facture_detail_screen.dart';

final appRouterProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authStateProvider);

  return GoRouter(
    initialLocation: '/home',
    redirect: (context, state) {
      final isAuth = authState.status == AuthStatus.authenticated;
      final isLoggingIn = state.matchedLocation == '/login';

      if (!isAuth && !isLoggingIn) {
        return '/login';
      }
      if (isAuth && isLoggingIn) {
        return '/home';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/login',
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: '/home',
        builder: (context, state) => const HomeScreen(),
      ),
      GoRoute(
        path: '/scan',
        builder: (context, state) => const CameraScreen(),
      ),
      GoRoute(
        path: '/preview',
        builder: (context, state) => const PreviewScreen(),
      ),
      GoRoute(
        path: '/confirmation',
        builder: (context, state) => const ConfirmationScreen(),
      ),
      GoRoute(
        path: '/factures',
        builder: (context, state) => const FactureListScreen(),
      ),
      GoRoute(
        path: '/factures/:id',
        builder: (context, state) {
          final id = state.pathParameters['id'] ?? '';
          return FactureDetailScreen(factureId: id);
        },
      ),
    ],
  );
});
