import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ApiService } from './api.service';

describe('ApiService', () => {
  let api: ApiService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    api = TestBed.inject(ApiService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('lit le total de la pagination dans X-Total-Count et ignore les filtres vides', () => {
    let result: { items: number[]; total: number } | undefined;
    api.getPage<number>('/api/factures', { limit: 2, offset: 0, statut: '', client_id: undefined })
      .subscribe(page => (result = page));

    const req = http.expectOne(r => r.url.endsWith('/api/factures'));
    expect(req.request.params.get('limit')).toBe('2');
    expect(req.request.params.has('statut')).toBeFalse();
    expect(req.request.params.has('client_id')).toBeFalse();
    req.flush([1, 2], { headers: { 'X-Total-Count': '7' } });

    expect(result).toEqual({ items: [1, 2], total: 7 });
  });
});
