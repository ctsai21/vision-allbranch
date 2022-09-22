import { Injectable } from '@angular/core';
import { environment } from '../environments/environment';

import { Subject, Observable } from 'rxjs';
import { webSocket, WebSocketSubject } from 'rxjs/webSocket';

import { VisionMsgTypes, VisionMsg, VisionUpdate } from './vision-socket.model';

export const WS_URL = (environment.production? 'wss://' : 'ws://') + location.host + '/ws';

@Injectable({
  providedIn: 'root'
})
export class VisionSocketService {

  constructor() {
    this.connect();
  }

  public subscribeToChannel(channel: string) {
    this.ws.next({
      'type': VisionMsgTypes.SUBSCRIBE,
      'message': channel
    });
  }

  public unsubscribeFromChannel(channel: string) {
    this.ws.next({
      'type': VisionMsgTypes.UNSUBSCRIBE,
      'message': channel
    });
  }

  public connect() {
    this.ws = webSocket(WS_URL);
    this.ws$ = this.ws.asObservable();
    this.ws$.subscribe(
      // Called whenever there is a message from the server:
      msg => console.log('WS message received:', msg),
      // Called if WebSocket API signals some kind of error:
      err => console.log('WS error:', err),
      // Called when connection is closed (for whatever reason):
      () => console.log('WS complete.')
    );
  }

  public status$: Subject<MessageEvent>;
  private ws: WebSocketSubject<VisionMsg | VisionUpdate>;
  public ws$: Observable<VisionUpdate | VisionMsg>;
}
