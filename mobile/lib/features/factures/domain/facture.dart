// Modèles alignés sur les réponses de invoice-service :
// - GET /api/factures          -> FactureListItem
// - GET /api/factures/{id}     -> FactureRead (montants à plat, lignes, extractions)
// - POST /api/factures/upload  -> FactureUploadResponse
// Les données comptables sont regroupées côté mobile dans [Extraction] pour l'affichage.

double? _toDouble(dynamic value) => (value as num?)?.toDouble();

class LigneFacture {
  final String? id;
  final String description;
  final double quantite;
  final double prixUnitaireHt;
  final double tauxTva;
  final double montantTtc;

  const LigneFacture({
    this.id,
    required this.description,
    this.quantite = 1,
    this.prixUnitaireHt = 0,
    this.tauxTva = 20,
    this.montantTtc = 0,
  });

  double get montantHt => quantite * prixUnitaireHt;

  factory LigneFacture.fromJson(Map<String, dynamic> json) {
    return LigneFacture(
      id: json['id'] as String?,
      description: json['description'] as String? ?? '',
      quantite: _toDouble(json['quantite']) ?? 1,
      prixUnitaireHt: _toDouble(json['prix_unitaire_ht']) ?? 0,
      tauxTva: _toDouble(json['taux_tva']) ?? 20,
      montantTtc: _toDouble(json['montant_ttc']) ?? 0,
    );
  }
}

class Extraction {
  final String? fournisseur;
  final String? numeroFacture;
  final String? dateFacture;
  final String? dateEcheance;
  final double? montantHt;
  final double? montantTva;
  final double? montantTtc;
  final String devise;
  final String? categorie;
  final double? confidenceScore;
  final List<LigneFacture> lignes;

  const Extraction({
    this.fournisseur,
    this.numeroFacture,
    this.dateFacture,
    this.dateEcheance,
    this.montantHt,
    this.montantTva,
    this.montantTtc,
    this.devise = 'EUR',
    this.categorie,
    this.confidenceScore,
    this.lignes = const [],
  });

  /// Contrôle HT + TVA = TTC (tolérance de 5 centimes)
  bool get regleHtTvaOk {
    if (montantHt == null || montantTva == null || montantTtc == null) return true;
    return ((montantHt! + montantTva!) - montantTtc!).abs() < 0.05;
  }

  /// Construit l'extraction à partir des champs à plat de la facture.
  /// Renvoie null tant que l'OCR / LLM n'a rien produit.
  static Extraction? fromFactureJson(Map<String, dynamic> json) {
    final rawLignes = json['lignes'] as List<dynamic>? ?? const [];
    final rawExtractions = json['extractions'] as List<dynamic>? ?? const [];
    final lastExtraction = rawExtractions.isNotEmpty
        ? rawExtractions.last as Map<String, dynamic>
        : null;

    final extraction = Extraction(
      fournisseur: json['fournisseur'] as String?,
      numeroFacture: json['numero_facture'] as String?,
      dateFacture: json['date_facture'] as String?,
      dateEcheance: json['date_echeance'] as String?,
      montantHt: _toDouble(json['montant_ht']),
      montantTva: _toDouble(json['montant_tva']),
      montantTtc: _toDouble(json['montant_ttc']),
      devise: json['devise'] as String? ?? 'EUR',
      categorie: json['categorie'] as String?,
      confidenceScore: _toDouble(lastExtraction?['confidence_score']),
      lignes: rawLignes
          .map((l) => LigneFacture.fromJson(l as Map<String, dynamic>))
          .toList(),
    );

    final hasData = extraction.fournisseur != null ||
        extraction.numeroFacture != null ||
        extraction.montantTtc != null ||
        extraction.lignes.isNotEmpty;
    return hasData ? extraction : null;
  }
}

class Facture {
  final String id;
  final String cabinetId;
  final String clientId;
  final String nomFichierOriginal;
  final String statut;
  final String? commentaireRejet;
  final DateTime dateReception;
  final DateTime? dateValidation;
  final Extraction? extraction;

  const Facture({
    required this.id,
    required this.cabinetId,
    required this.clientId,
    required this.nomFichierOriginal,
    required this.statut,
    this.commentaireRejet,
    required this.dateReception,
    this.dateValidation,
    this.extraction,
  });

  factory Facture.fromJson(Map<String, dynamic> json) {
    final validee = json['validee_le'] as String?;
    return Facture(
      id: json['id'] as String? ?? '',
      cabinetId: json['cabinet_id'] as String? ?? '',
      clientId: json['client_id'] as String? ?? '',
      nomFichierOriginal: json['filename'] as String? ?? '',
      statut: json['statut'] as String? ?? 'RECUE',
      commentaireRejet: json['motif_rejet'] as String?,
      dateReception:
          DateTime.tryParse(json['created_at'] as String? ?? '')?.toLocal() ?? DateTime.now(),
      dateValidation: validee != null ? DateTime.tryParse(validee)?.toLocal() : null,
      extraction: Extraction.fromFactureJson(json),
    );
  }
}
