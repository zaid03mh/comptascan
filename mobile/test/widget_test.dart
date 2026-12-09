import 'package:flutter_test/flutter_test.dart';
import 'package:comptascan_mobile/features/auth/domain/user.dart';
import 'package:comptascan_mobile/features/factures/domain/facture.dart';

void main() {
  group('Mobile Domain Model Tests', () {
    test('User model parses json correctly', () {
      final json = {
        'id': 'user-123',
        'email': 'client@test.fr',
        'cabinet_id': 'cab-456',
        'role': 'CLIENT',
        'statut': 'ACTIF',
      };

      final user = User.fromJson(json);

      expect(user.id, equals('user-123'));
      expect(user.email, equals('client@test.fr'));
      expect(user.cabinetId, equals('cab-456'));
      expect(user.role, equals(UserRole.client));
      expect(user.statut, equals('ACTIF'));
    });

    test('Facture model parses the invoice-service detail payload', () {
      final json = {
        'id': 'fac-789',
        'cabinet_id': 'cab-456',
        'client_id': 'cli-001',
        'statut': 'VALIDEE',
        'storage_path': 'cab-456/cli-001/2026/11/fac-789.jpg',
        'filename': 'facture_sncf.jpg',
        'mime_type': 'image/jpeg',
        'fournisseur': 'SNCF Voyageurs',
        'numero_facture': 'SNCF-9942',
        'montant_ht': 100.0,
        'montant_tva': 20.0,
        'montant_ttc': 120.0,
        'devise': 'EUR',
        'motif_rejet': null,
        'created_at': '2026-11-13T10:00:00Z',
        'updated_at': '2026-11-13T10:05:00Z',
        'lignes': [
          {
            'description': 'Billet TGV Paris-Lyon',
            'quantite': 1.0,
            'prix_unitaire_ht': 100.0,
            'taux_tva': 20.0,
            'montant_ttc': 120.0,
          }
        ],
        'extractions': [
          {'id': 'ext-111', 'confidence_score': 0.97},
        ],
      };

      final facture = Facture.fromJson(json);

      expect(facture.id, equals('fac-789'));
      expect(facture.statut, equals('VALIDEE'));
      expect(facture.nomFichierOriginal, equals('facture_sncf.jpg'));
      expect(facture.extraction, isNotNull);
      expect(facture.extraction!.fournisseur, equals('SNCF Voyageurs'));
      expect(facture.extraction!.montantTtc, equals(120.0));
      expect(facture.extraction!.regleHtTvaOk, isTrue);
      expect(facture.extraction!.confidenceScore, equals(0.97));
      expect(facture.extraction!.lignes.length, equals(1));
      expect(facture.extraction!.lignes.first.montantHt, equals(100.0));
    });

    test('Facture without extracted data has no extraction', () {
      final facture = Facture.fromJson({
        'id': 'fac-1',
        'cabinet_id': 'cab-1',
        'client_id': 'cli-1',
        'statut': 'RECUE',
        'filename': 'ticket.jpg',
        'created_at': '2026-11-13T10:00:00Z',
      });

      expect(facture.statut, equals('RECUE'));
      expect(facture.extraction, isNull);
    });
  });
}

