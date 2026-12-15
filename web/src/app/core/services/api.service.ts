import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, map } from 'rxjs';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private http = inject(HttpClient);
  private baseUrl = environment.apiUrl;

  get<T>(endpoint: string, params?: object): Observable<T> {
    return this.http.get<T>(`${this.baseUrl}${endpoint}`, { params: this.toParams(params) });
  }

  /** Liste paginée : les éléments et le total (en-tête X-Total-Count) */
  getPage<T>(endpoint: string, params?: object): Observable<{ items: T[]; total: number }> {
    return this.http.get<T[]>(`${this.baseUrl}${endpoint}`, { params: this.toParams(params), observe: 'response' }).pipe(
      map(res => ({
        items: res.body ?? [],
        total: Number(res.headers.get('X-Total-Count') ?? res.body?.length ?? 0)
      }))
    );
  }

  post<T>(endpoint: string, body: any): Observable<T> {
    return this.http.post<T>(`${this.baseUrl}${endpoint}`, body);
  }

  put<T>(endpoint: string, body: any): Observable<T> {
    return this.http.put<T>(`${this.baseUrl}${endpoint}`, body);
  }

  patch<T>(endpoint: string, body: any): Observable<T> {
    return this.http.patch<T>(`${this.baseUrl}${endpoint}`, body);
  }

  delete<T>(endpoint: string): Observable<T> {
    return this.http.delete<T>(`${this.baseUrl}${endpoint}`);
  }

  getBlob(endpoint: string, params?: object): Observable<Blob> {
    return this.http.get(`${this.baseUrl}${endpoint}`, { params: this.toParams(params), responseType: 'blob' });
  }

  postFormData<T>(endpoint: string, formData: FormData): Observable<T> {
    return this.http.post<T>(`${this.baseUrl}${endpoint}`, formData);
  }

  /** Ignore les filtres vides (undefined, null, '') */
  private toParams(params?: object): HttpParams {
    let httpParams = new HttpParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          httpParams = httpParams.set(key, String(value));
        }
      });
    }
    return httpParams;
  }
}
