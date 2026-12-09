enum UserRole {
  adminCabinet,
  comptable,
  client;

  static UserRole fromString(String role) {
    switch (role.toUpperCase()) {
      case 'ADMIN_CABINET':
        return UserRole.adminCabinet;
      case 'COMPTABLE':
        return UserRole.comptable;
      case 'CLIENT':
      default:
        return UserRole.client;
    }
  }

  String toServerString() {
    switch (this) {
      case UserRole.adminCabinet:
        return 'ADMIN_CABINET';
      case UserRole.comptable:
        return 'COMPTABLE';
      case UserRole.client:
        return 'CLIENT';
    }
  }
}

class User {
  final String id;
  final String email;
  final String cabinetId;
  final UserRole role;
  final String statut;
  final String? nom;
  final String? prenom;

  const User({
    required this.id,
    required this.email,
    required this.cabinetId,
    required this.role,
    required this.statut,
    this.nom,
    this.prenom,
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] ?? json['user_id'] ?? '',
      email: json['email'] ?? '',
      cabinetId: json['cabinet_id'] ?? '',
      role: UserRole.fromString(json['role'] ?? 'CLIENT'),
      statut: json['statut'] ?? 'ACTIF',
      nom: json['nom'],
      prenom: json['prenom'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'email': email,
      'cabinet_id': cabinetId,
      'role': role.toServerString(),
      'statut': statut,
      'nom': nom,
      'prenom': prenom,
    };
  }
}

class AuthToken {
  final String accessToken;
  final String refreshToken;
  final String tokenType;
  final int expiresIn;
  final User user;

  const AuthToken({
    required this.accessToken,
    required this.refreshToken,
    required this.tokenType,
    required this.expiresIn,
    required this.user,
  });

  factory AuthToken.fromJson(Map<String, dynamic> json, String email) {
    return AuthToken(
      accessToken: json['access_token'] ?? '',
      refreshToken: json['refresh_token'] ?? '',
      tokenType: json['token_type'] ?? 'bearer',
      expiresIn: json['expires_in'] ?? 900,
      user: User(
        id: json['user_id'] ?? '',
        email: email,
        cabinetId: json['cabinet_id'] ?? '',
        role: UserRole.fromString(json['role'] ?? 'CLIENT'),
        statut: 'ACTIF',
      ),
    );
  }
}

