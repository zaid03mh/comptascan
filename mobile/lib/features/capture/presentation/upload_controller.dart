import 'dart:io';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../data/upload_api.dart';
import '../../auth/presentation/auth_controller.dart';
import '../../factures/domain/facture.dart';

final uploadApiProvider = Provider<UploadApi>((ref) {
  final dioClient = ref.watch(dioClientProvider);
  return UploadApi(dioClient);
});

enum UploadStatus { idle, uploading, success, error }

class UploadState {
  final UploadStatus status;
  final File? selectedFile;
  final Facture? uploadedFacture;
  final String? errorMessage;

  const UploadState({
    this.status = UploadStatus.idle,
    this.selectedFile,
    this.uploadedFacture,
    this.errorMessage,
  });

  UploadState copyWith({
    UploadStatus? status,
    File? selectedFile,
    Facture? uploadedFacture,
    String? errorMessage,
  }) {
    return UploadState(
      status: status ?? this.status,
      selectedFile: selectedFile ?? this.selectedFile,
      uploadedFacture: uploadedFacture ?? this.uploadedFacture,
      errorMessage: errorMessage ?? this.errorMessage,
    );
  }
}

class UploadController extends StateNotifier<UploadState> {
  final UploadApi _uploadApi;

  UploadController(this._uploadApi) : super(const UploadState());

  void setFile(File file) {
    state = state.copyWith(
      selectedFile: file,
      status: UploadStatus.idle,
      errorMessage: null,
    );
  }

  Future<Facture?> upload(String clientId) async {
    final file = state.selectedFile;
    if (file == null) return null;

    state = state.copyWith(status: UploadStatus.uploading, errorMessage: null);

    try {
      final facture = await _uploadApi.uploadFacture(
        file: file,
        clientId: clientId,
      );

      state = state.copyWith(
        status: UploadStatus.success,
        uploadedFacture: facture,
      );
      return facture;
    } on DioException catch (e) {
      // 403 = accès suspendu par le cabinet : on affiche le message du serveur
      final data = e.response?.data;
      final detail = data is Map ? data['detail'] : null;
      state = state.copyWith(
        status: UploadStatus.error,
        errorMessage: e.response?.statusCode == 403 && detail is String
            ? detail
            : 'Échec de l\'envoi du document. Veuillez réessayer.',
      );
      return null;
    } catch (e) {
      state = state.copyWith(
        status: UploadStatus.error,
        errorMessage: 'Échec de l\'envoi du document. Veuillez réessayer.',
      );
      return null;
    }
  }

  void reset() {
    state = const UploadState();
  }
}

final uploadControllerProvider =
    StateNotifierProvider<UploadController, UploadState>((ref) {
  final api = ref.watch(uploadApiProvider);
  return UploadController(api);
});

