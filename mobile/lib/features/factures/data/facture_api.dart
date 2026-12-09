import 'dart:typed_data';
import 'package:dio/dio.dart';
import '../../../core/network/dio_client.dart';
import '../domain/facture.dart';

class FactureApi {
  final DioClient _client;

  FactureApi(this._client);

  Future<List<Facture>> getFactures({String? statut}) async {
    final queryParams = <String, dynamic>{};
    if (statut != null && statut.isNotEmpty) queryParams['statut'] = statut;

    final response = await _client.dio.get(
      '/api/factures',
      queryParameters: queryParams,
    );

    final list = response.data as List<dynamic>;
    return list.map((json) => Facture.fromJson(json as Map<String, dynamic>)).toList();
  }

  Future<Facture> getFactureById(String id) async {
    final response = await _client.dio.get('/api/factures/$id');
    return Facture.fromJson(response.data as Map<String, dynamic>);
  }

  /// L'image est protégée par le JWT : on la télécharge via Dio (l'intercepteur
  /// ajoute le header Authorization et gère le refresh) au lieu de Image.network.
  Future<Uint8List> getFactureImageBytes(String id) async {
    final response = await _client.dio.get<List<int>>(
      '/api/factures/$id/raw',
      options: Options(responseType: ResponseType.bytes),
    );
    return Uint8List.fromList(response.data ?? const []);
  }
}

