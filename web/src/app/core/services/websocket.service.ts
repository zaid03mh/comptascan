import { Injectable, inject, OnDestroy } from '@angular/core';
import { BehaviorSubject, Observable, Subject } from 'rxjs';
import { filter } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import { AuthService } from '../auth/auth.service';

/**
 * Événement diffusé par notification-service : c'est directement le payload de
 * l'événement RabbitMQ (ex. { event: 'invoice.extracted', invoice_id, fournisseur, ... }).
 */
export interface NotificationEvent {
  event: string;
  invoice_id?: string;
  cabinet_id?: string;
  client_id?: string;
  fournisseur?: string;
  montant_ttc?: number;
  [key: string]: unknown;
}

@Injectable({
  providedIn: 'root'
})
export class WebSocketService implements OnDestroy {
  private authService = inject(AuthService);
  private socket: WebSocket | null = null;
  private reconnectTimeout: any = null;
  private isDestroyed = false;

  private isConnectedSubject = new BehaviorSubject<boolean>(false);
  public isConnected$ = this.isConnectedSubject.asObservable();

  private messagesSubject = new Subject<NotificationEvent>();
  public messages$ = this.messagesSubject.asObservable();

  constructor() {
    this.authService.currentUser$.subscribe(user => {
      if (user) {
        this.connect();
      } else {
        this.disconnect();
      }
    });
  }

  public connect(): void {
    if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
      return;
    }

    const token = this.authService.getToken();
    if (!token) return;

    try {
      const url = `${environment.wsUrl}?token=${encodeURIComponent(token)}`;
      this.socket = new WebSocket(url);

      this.socket.onopen = () => {
        this.isConnectedSubject.next(true);
      };

      this.socket.onmessage = (event) => {
        if (event.data === 'pong') return;
        try {
          const parsed = JSON.parse(event.data);
          this.messagesSubject.next(parsed);
        } catch (e) {
          console.warn('Invalid WebSocket payload received:', event.data);
        }
      };

      this.socket.onclose = () => {
        this.isConnectedSubject.next(false);
        this.scheduleReconnect();
      };

      this.socket.onerror = () => {
        this.isConnectedSubject.next(false);
        if (this.socket) {
          this.socket.close();
        }
      };
    } catch (e) {
      this.scheduleReconnect();
    }
  }

  public disconnect(): void {
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
      this.reconnectTimeout = null;
    }
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
    this.isConnectedSubject.next(false);
  }

  public onEvent(eventName: string): Observable<NotificationEvent> {
    return this.messages$.pipe(filter(msg => msg.event === eventName));
  }

  private scheduleReconnect(): void {
    if (this.isDestroyed || !this.authService.isAuthenticated()) return;
    if (this.reconnectTimeout) return;

    this.reconnectTimeout = setTimeout(() => {
      this.reconnectTimeout = null;
      this.connect();
    }, 4000);
  }

  ngOnDestroy(): void {
    this.isDestroyed = true;
    this.disconnect();
  }
}

