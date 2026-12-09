import 'dart:typed_data';
import '../domain/facture.dart';
import 'facture_api.dart';

class FactureRepository {
  final FactureApi _api;

  FactureRepository(this._api);

  Future<List<Facture>> getFactures({String? statut}) {
    return _api.getFactures(statut: statut);
  }

  Future<Facture> getFactureById(String id) {
    return _api.getFactureById(id);
  }

  Future<Uint8List> getFactureImageBytes(String id) {
    return _api.getFactureImageBytes(id);
  }
}

