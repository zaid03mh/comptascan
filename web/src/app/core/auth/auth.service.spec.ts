import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { AuthService } from './auth.service';
import { Role } from '../models/user.model';

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  const tokens = {
    access_token: 'access-123',
    refresh_token: '',
    token_type: 'bearer',
    expires_in: 900,
    role: Role.COMPTABLE,
    cabinet_id: 'cab-1',
    user_id: 'usr-1'
  };

  beforeEach(() => {
    localStorage.setItem('comptascan_refresh_token', 'ancien-jeton');
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])]
    });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('efface les jetons laissés dans localStorage par les anciennes versions', () => {
    expect(localStorage.getItem('comptascan_refresh_token')).toBeNull();
  });

  it('demande le refresh token en cookie HttpOnly et ne stocke rien dans le navigateur', () => {
    service.login('a@b.ma', 'secret').subscribe();

    const req = http.expectOne(r => r.url.endsWith('/api/auth/login'));
    expect(req.request.headers.get('X-Auth-Mode')).toBe('cookie');
    expect(req.request.withCredentials).toBeTrue();
    req.flush(tokens);
    http.expectOne(r => r.url.endsWith('/api/auth/me')).flush({ id: 'usr-1', email: 'a@b.ma', role: Role.COMPTABLE });

    expect(service.isAuthenticated()).toBeTrue();
    expect(service.getToken()).toBe('access-123');
    expect(JSON.stringify({ ...localStorage })).not.toContain('access-123');
    expect(service.hasRole(Role.COMPTABLE)).toBeTrue();
  });

  it('restaure la session au démarrage grâce au cookie', async () => {
    const restored = service.restoreSession();
    const req = http.expectOne(r => r.url.endsWith('/api/auth/refresh'));
    expect(req.request.body).toEqual({});
    req.flush(tokens);
    await restored;
    http.expectOne(r => r.url.endsWith('/api/auth/me')).flush({ id: 'usr-1', email: 'a@b.ma', role: Role.COMPTABLE });
    expect(service.isAuthenticated()).toBeTrue();
  });

  it('reste déconnecté si aucune session ne peut être restaurée', async () => {
    const restored = service.restoreSession();
    http.expectOne(r => r.url.endsWith('/api/auth/refresh')).flush({ detail: 'Session expirée' }, { status: 401, statusText: 'Unauthorized' });
    await restored;
    expect(service.isAuthenticated()).toBeFalse();
  });
});
