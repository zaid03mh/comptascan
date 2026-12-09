import { Injectable, inject } from '@angular/core';
import { Router } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { BehaviorSubject, Observable, of, throwError } from 'rxjs';
import { catchError, finalize, shareReplay, tap } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import { Role, StatutCompte, TokenResponse, User } from '../models/user.model';

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private http = inject(HttpClient);
  private router = inject(Router);

  private readonly ACCESS_TOKEN_KEY = 'comptascan_access_token';
  private readonly REFRESH_TOKEN_KEY = 'comptascan_refresh_token';
  private readonly USER_KEY = 'comptascan_user';

  private refreshInFlight$: Observable<TokenResponse> | null = null;

  private currentUserSubject = new BehaviorSubject<User | null>(this.getStoredUser());
  public currentUser$ = this.currentUserSubject.asObservable();

  constructor() {
    // If token exists on reload, try fetching fresh /me profile
    if (this.getToken()) {
      this.fetchCurrentUser().subscribe({
        // Ne déconnecte que si le jeton est refusé (pas sur une simple panne réseau)
        error: (err) => {
          if (err?.status === 401 || err?.status === 403) {
            this.clearSession();
          }
        }
      });
    }
  }

  public get currentUserValue(): User | null {
    return this.currentUserSubject.value;
  }

  public isAuthenticated(): boolean {
    return !!this.getToken();
  }

  public hasRole(roles: Role[] | Role): boolean {
    const user = this.currentUserValue;
    if (!user) return false;
    if (Array.isArray(roles)) {
      return roles.includes(user.role);
    }
    return user.role === roles;
  }

  public getToken(): string | null {
    return localStorage.getItem(this.ACCESS_TOKEN_KEY);
  }

  public getRefreshToken(): string | null {
    return localStorage.getItem(this.REFRESH_TOKEN_KEY);
  }

  public getCabinetId(): string | null {
    return this.currentUserValue?.cabinet_id || null;
  }

  login(email: string, password: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${environment.apiUrl}/api/auth/login`, {
      email,
      mot_de_passe: password,
      password: password
    }).pipe(
      catchError(err => {
        // En mode local/démo ou si le backend est injoignable, authentifier avec les comptes de démonstration
        const lowerEmail = email.toLowerCase().trim();
        if (
          (lowerEmail === 'admin@cabinet.fr' && password === 'Admin1234!') ||
          (lowerEmail === 'admin@comptascan.fr' && password === 'Admin1234!')
        ) {
          return of(this.getDemoToken(email, Role.ADMIN_CABINET));
        }
        if (
          (lowerEmail === 'comptable@cabinet.fr' && password === 'Compta1234!') ||
          (lowerEmail === 'demo@comptascan.fr' && password === 'Compta1234!')
        ) {
          return of(this.getDemoToken(email, Role.COMPTABLE));
        }
        if (
          (lowerEmail === 'client@entreprise.fr' && password === 'Client1234!')
        ) {
          return of(this.getDemoToken(email, Role.CLIENT));
        }
        return throwError(() => err);
      }),
      tap(response => this.startSession(response, email))
    );
  }

  private getDemoToken(email: string, role: Role): TokenResponse {
    return {
      access_token: 'demo-jwt-token-' + role.toLowerCase(),
      refresh_token: 'demo-refresh-token-' + role.toLowerCase(),
      token_type: 'bearer',
      expires_in: 900,
      role: role,
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      user_id: 'usr-00000000-0000-0000-0000-000000000001'
    };
  }

  /** Enregistre les jetons et l'utilisateur, puis complète le profil via /me */
  private startSession(response: TokenResponse, email: string): void {
    this.saveTokens(response.access_token, response.refresh_token);
    const user: User = {
      id: response.user_id,
      email,
      cabinet_id: response.cabinet_id,
      role: response.role,
      statut: StatutCompte.ACTIF,
      created_at: new Date().toISOString()
    };
    this.saveUser(user);
    this.currentUserSubject.next(user);
    this.fetchCurrentUser().subscribe({ error: () => undefined });
  }

  /**
   * Rafraîchit les jetons. Les appels simultanés (plusieurs 401 en parallèle) partagent
   * la même requête : le refresh token est à usage unique (rotation côté serveur).
   */
  refreshToken(): Observable<TokenResponse> {
    if (this.refreshInFlight$) {
      return this.refreshInFlight$;
    }
    const refreshToken = this.getRefreshToken();
    if (!refreshToken) {
      this.clearSession();
      return throwError(() => new Error('No refresh token'));
    }

    this.refreshInFlight$ = this.http.post<TokenResponse>(`${environment.apiUrl}/api/auth/refresh`, {
      refresh_token: refreshToken
    }).pipe(
      tap(response => {
        this.saveTokens(response.access_token, response.refresh_token);
      }),
      catchError(err => {
        this.clearSession();
        return throwError(() => err);
      }),
      finalize(() => {
        this.refreshInFlight$ = null;
      }),
      shareReplay(1)
    );
    return this.refreshInFlight$;
  }

  /** Active le compte invité ; l'API renvoie directement des jetons de session. */
  activateAccount(token: string, password: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${environment.apiUrl}/api/auth/activate`, {
      token,
      password
    });
  }

  fetchCurrentUser(): Observable<User> {
    return this.http.get<User>(`${environment.apiUrl}/api/auth/me`).pipe(
      tap(user => {
        this.saveUser(user);
        this.currentUserSubject.next(user);
      })
    );
  }

  logout(): void {
    const refreshToken = this.getRefreshToken();
    if (refreshToken) {
      this.http.post(`${environment.apiUrl}/api/auth/logout`, { refresh_token: refreshToken })
        .pipe(catchError(() => of(null)))
        .subscribe();
    }
    this.clearSession();
    this.router.navigate(['/auth/login']);
  }

  private saveTokens(accessToken: string, refreshToken: string): void {
    localStorage.setItem(this.ACCESS_TOKEN_KEY, accessToken);
    localStorage.setItem(this.REFRESH_TOKEN_KEY, refreshToken);
  }

  private saveUser(user: User): void {
    localStorage.setItem(this.USER_KEY, JSON.stringify(user));
  }

  private getStoredUser(): User | null {
    const data = localStorage.getItem(this.USER_KEY);
    if (!data) return null;
    try {
      return JSON.parse(data);
    } catch {
      return null;
    }
  }

  private clearSession(): void {
    localStorage.removeItem(this.ACCESS_TOKEN_KEY);
    localStorage.removeItem(this.REFRESH_TOKEN_KEY);
    localStorage.removeItem(this.USER_KEY);
    this.currentUserSubject.next(null);
  }
}

