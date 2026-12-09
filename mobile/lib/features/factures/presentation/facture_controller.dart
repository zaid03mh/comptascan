import 'dart:typed_data';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../auth/presentation/auth_controller.dart';
import '../data/facture_api.dart';
import '../data/facture_repository.dart';
import '../domain/facture.dart';

final factureApiProvider = Provider<FactureApi>((ref) {
  final dioClient = ref.watch(dioClientProvider);
  return FactureApi(dioClient);
});

final factureRepositoryProvider = Provider<FactureRepository>((ref) {
  final api = ref.watch(factureApiProvider);
  return FactureRepository(api);
});

class FactureListState {
  final bool isLoading;
  final List<Facture> factures;
  final String? filterStatus;
  final String searchQuery;
  final String? errorMessage;

  const FactureListState({
    this.isLoading = true,
    this.factures = const [],
    this.filterStatus,
    this.searchQuery = '',
    this.errorMessage,
  });

  FactureListState copyWith({
    bool? isLoading,
    List<Facture>? factures,
    String? filterStatus,
    String? searchQuery,
    String? errorMessage,
  }) {
    return FactureListState(
      isLoading: isLoading ?? this.isLoading,
      factures: factures ?? this.factures,
      filterStatus: filterStatus ?? this.filterStatus,
      searchQuery: searchQuery ?? this.searchQuery,
      errorMessage: errorMessage ?? this.errorMessage,
    );
  }

  List<Facture> get filteredFactures {
    var result = factures;
    if (filterStatus != null && filterStatus!.isNotEmpty && filterStatus != 'TOUS') {
      result = result.where((f) => f.statut == filterStatus).toList();
    }
    if (searchQuery.isNotEmpty) {
      final q = searchQuery.toLowerCase();
      result = result.where((f) {
        final supplier = f.extraction?.fournisseur?.toLowerCase() ?? '';
        final file = f.nomFichierOriginal.toLowerCase();
        return supplier.contains(q) || file.contains(q);
      }).toList();
    }
    return result;
  }
}

class FactureListController extends StateNotifier<FactureListState> {
  final FactureRepository _repository;

  FactureListController(this._repository) : super(const FactureListState()) {
    loadFactures();
  }

  Future<void> loadFactures() async {
    state = state.copyWith(isLoading: true, errorMessage: null);
    try {
      final list = await _repository.getFactures();
      state = state.copyWith(isLoading: false, factures: list);
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        errorMessage: 'Impossible de charger vos pièces. Vérifiez votre connexion.',
      );
    }
  }

  void setFilterStatus(String? status) {
    state = state.copyWith(filterStatus: status);
  }

  void setSearchQuery(String query) {
    state = state.copyWith(searchQuery: query);
  }
}

final factureListControllerProvider =
    StateNotifierProvider<FactureListController, FactureListState>((ref) {
  final repo = ref.watch(factureRepositoryProvider);
  return FactureListController(repo);
});

final factureImageProvider =
    FutureProvider.autoDispose.family<Uint8List, String>((ref, id) async {
  final repo = ref.watch(factureRepositoryProvider);
  return repo.getFactureImageBytes(id);
});

final factureDetailProvider =
    FutureProvider.family<Facture, String>((ref, id) async {
  final repo = ref.watch(factureRepositoryProvider);
  return repo.getFactureById(id);
});

