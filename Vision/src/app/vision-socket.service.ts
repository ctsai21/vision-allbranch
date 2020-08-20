import { Injectable } from '@angular/core';

import { Subject, Observable, Observer } from 'rxjs';
import { webSocket, WebSocketSubject } from 'rxjs/webSocket';

import * as socketIo from 'socket.io-client';
import { Socket, EngineSocket } from 'socket.io';

import { VisionMsgTypes, VisionMsg, VisionUpdate } from './vision-socket.model';

export const WS_URL = 'ws://'+location.hostname+':9090/ws';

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
      msg => console.log('message received:', msg),
      // Called whenever there is a message from the server    
      err => console.log(err),
      // Called if WebSocket API signals some kind of error    
      () => console.log('complete')
      // Called when connection is closed (for whatever reason)
    );

    this.status$ = Observable.create((obs: Observer<any>) => {
      this.socket.on('disconnect', obs.next.bind(obs));
      this.socket.on('error', obs.error.bind(obs));
    });
  }

  public status$: Subject<MessageEvent>;
  private socket: Socket & EngineSocket;
  private ws: WebSocketSubject<VisionMsg | VisionUpdate>;
  public ws$: Observable<VisionUpdate | VisionMsg>;
}
