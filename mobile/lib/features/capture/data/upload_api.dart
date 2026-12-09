import 'dart:io';
import 'package:dio/dio.dart';
import '../../../core/network/dio_client.dart';
import '../../factures/domain/facture.dart';

class UploadApi {
  final DioClient _client;

  UploadApi(this._client);

  Future<Facture> uploadFacture({
    required File file,
    required String clientId,
  }) async {
    final fileName = file.path.split(Platform.pathSeparator).last;

    final formData = FormData.fromMap({
      'client_id': clientId,
      'file': await MultipartFile.fromFile(
        file.path,
        filename: fileName,
      ),
    });

    final response = await _client.dio.post(
      '/api/factures/upload',
      data: formData,
      options: Options(
        contentType: 'multipart/form-data',
      ),
    );

    return Facture.fromJson(response.data as Map<String, dynamic>);
  }
}

