import { Injectable, inject } from '@angular/core';
import { Router } from '@angular/router';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { BehaviorSubject, Observable, firstValueFrom, of, throwError } from 'rxjs';
import { catchError, finalize, shareReplay, tap } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import { Role, StatutCompte, TokenResponse, User } from '../models/user.model';

/**
 * Session web sans jeton dans le stockage du navigateur :
 * - le refresh token vit dans un cookie HttpOnly posé par auth-service (en-tête X-Auth-Mode: cookie),
 *   illisible par le JavaScript de la page, donc par une éventuelle faille XSS ;
 * - l'access token (15 min) ne vit qu'en mémoire ; après un rechargement de page, la session
 *   est restaurée par un appel à /refresh (voir restoreSession, lancé au démarrage de l'app).
 */
@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private http = inject(HttpClient);
  private router = inject(Router);

  /** Demande à auth-service le refresh token en cookie HttpOnly */
  private readonly cookieMode = { headers: new HttpHeaders({ 'X-Auth-Mode': 'cookie' }), withCredentials: true };

  private accessToken: string | null = null;
  private refreshInFlight$: Observable<TokenResponse> | null = null;

  private currentUserSubject = new BehaviorSubject<User | null>(null);
  public currentUser$ = this.currentUserSubject.asObservable();

  constructor() {
    // Les versions précédentes rangeaient les jetons dans localStorage : on les efface
    for (const key of ['comptascan_access_token', 'comptascan_refresh_token', 'comptascan_user']) {
      localStorage.removeItem(key);
    }
  }

  /** Au démarrage : reprend la session existante grâce au cookie, sinon reste déconnecté. */
  restoreSession(): Promise<void> {
    return firstValueFrom(
      this.http.post<TokenResponse>(`${environment.apiUrl}/api/auth/refresh`, {}, this.cookieMode).pipe(
        tap(response => this.startSession(response)),
        catchError(() => of(null))
      )
    ).then(() => undefined);
  }

  public get currentUserValue(): User | null {
    return this.currentUserSubject.value;
  }

  public isAuthenticated(): boolean {
    return !!this.accessToken;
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
    return this.accessToken;
  }

  public getCabinetId(): string | null {
    return this.currentUserValue?.cabinet_id || null;
  }

  login(email: string, password: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${environment.apiUrl}/api/auth/login`, {
      email,
      password
    }, this.cookieMode).pipe(
      tap(response => this.startSession(response, email))
    );
  }

  /** Garde l'access token en mémoire et l'utilisateur, puis complète le profil via /me */
  private startSession(response: TokenResponse, email = ''): void {
    this.accessToken = response.access_token;
    const user: User = {
      id: response.user_id,
      email: email || this.currentUserValue?.email || '',
      cabinet_id: response.cabinet_id,
      role: response.role,
      statut: StatutCompte.ACTIF,
      created_at: new Date().toISOString()
    };
    this.currentUserSubject.next(user);
    this.fetchCurrentUser().subscribe({ error: () => undefined });
  }

  /**
   * Rafraîchit l'access token (le cookie part tout seul). Les appels simultanés partagent la
   * même requête : le refresh token est à usage unique (rotation côté serveur).
   */
  refreshToken(): Observable<TokenResponse> {
    if (this.refreshInFlight$) {
      return this.refreshInFlight$;
    }

    this.refreshInFlight$ = this.http.post<TokenResponse>(
      `${environment.apiUrl}/api/auth/refresh`, {}, this.cookieMode
    ).pipe(
      tap(response => {
        this.accessToken = response.access_token;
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

  /** Mot de passe oublié : l'API répond de la même façon que le compte existe ou non. */
  forgotPassword(email: string): Observable<{ message: string }> {
    return this.http.post<{ message: string }>(`${environment.apiUrl}/api/auth/password/forgot`, { email });
  }

  /** Nouveau mot de passe à partir du lien reçu par e-mail (ferme toutes les sessions). */
  resetPassword(token: string, password: string): Observable<{ message: string }> {
    return this.http.post<{ message: string }>(
      `${environment.apiUrl}/api/auth/password/reset`,
      { token, password },
      this.cookieMode
    );
  }

  /** Active le compte invité ; l'API renvoie directement des jetons de session. */
  activateAccount(token: string, password: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${environment.apiUrl}/api/auth/activate`, {
      token,
      password
    }, this.cookieMode);
  }

  fetchCurrentUser(): Observable<User> {
    return this.http.get<User>(`${environment.apiUrl}/api/auth/me`).pipe(
      tap(user => this.currentUserSubject.next(user))
    );
  }

  logout(): void {
    // Révoque le refresh token côté serveur et efface le cookie
    this.http.post(`${environment.apiUrl}/api/auth/logout`, {}, this.cookieMode)
      .pipe(catchError(() => of(null)))
      .subscribe();
    this.clearSession();
    this.router.navigate(['/auth/login']);
  }

  private clearSession(): void {
    this.accessToken = null;
    this.currentUserSubject.next(null);
  }
}
