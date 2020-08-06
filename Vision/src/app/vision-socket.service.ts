import { Injectable } from '@angular/core';

import { Subject, Observable, Observer } from 'rxjs';
import { webSocket, WebSocketSubject } from 'rxjs/webSocket';

import * as socketIo from 'socket.io-client';
import { Socket, EngineSocket } from 'socket.io';

import { VisionMsgTypes, VisionMsg, VisionUpdate } from './vision-socket.model';

export const WSIO_URL = 'ws://localhost:3000';
export const WS_URL = 'ws://'+location.hostname+':9090/ws';

@Injectable({
  providedIn: 'root'
})
export class VisionSocketService {

  constructor() {
    this.connect(WSIO_URL);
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

  public connect(url) {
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

    if (this.socket) {
      delete this.socket;
    }
    this.socket = socketIo(url);
    console.log(this.socket);
    const observer = {
      next: (data: Object) => {
        if ((this.socket as any).io.readyState === 'open') {
          this.socket.emit('message', JSON.stringify(data));
        }
      }
    };
    this.socket.on('ping', ()=>{
      console.log('PING');
    });
    this.socket.on('pong', () => {
      console.log('PONG');
    });
    this.socket.on('real-time', (...args) => {
      console.log('real-time:', args);
    });
    this.socket.on('checkId', (...args) => {
      console.log('checkId:', args);
    });
    this.socket.on('telemetryUpdate', (...args) => {
      console.log('telemetryUpdate:', args);
    });
    this.socket.on('error', (...args) => {
      console.trace('error:', args);
    });
    console.log('subscribing...');
    this.socket.emit('subscribe', { room: 'real-time' });
    this.socket.emit('subscribe', { room: 'telemetryUpdate' });
    this.socket.emit('subscribe', { room: 'global' });
    console.log('subscribed.');
    const observable = Observable.create((obs: Observer<any>) => {
      this.socket.on('message', (ev)=>{
        console.log('unknown socket message:', ev);
      });
      this.socket.on('telemetryUpdate', (msgs) => {
        for (const key in msgs) {
          const keyComponents = key.split('.');
          const path = keyComponents.pop();
          let msgSrc, scId, dataType, dataSubtype, metricType, sessId, vsId, vcId, pcId;
          if (path === 'plot') {
            [msgSrc, scId, sessId] = keyComponents;
          } else {
            [msgSrc, scId, dataType, dataSubtype, metricType, sessId, vsId, vcId, pcId] = keyComponents;
          }
          console.log('msgSrc: %s, scId: %s, dataType: %s, dataSubtype: %s, metricType: %s', msgSrc, scId, dataType, dataSubtype, metricType);
          console.log('sessId: %s, vsId: %s, vcId: %s, pcId: %s', sessId, vsId, vcId, pcId);
          console.log('%s:', key, msgs[key]);
        }
      });
      
      // this.ws.onmessage = obs.next.bind(obs);
      // this.ws.onerror = obs.error.bind(obs);
      // this.ws.onclose = obs.complete.bind(obs);
      return this.socket.disconnect.bind(this.socket);
    });
    this.data$ = Subject.create(observer, observable);

    this.status$ = Observable.create((obs: Observer<any>) => {
      this.socket.on('disconnect', obs.next.bind(obs));
      this.socket.on('error', obs.error.bind(obs));
    });
  }

  public data$: Subject<MessageEvent>;
  public status$: Subject<MessageEvent>;
  private socket: Socket & EngineSocket;
  private ws: WebSocketSubject<VisionMsg | VisionUpdate>;
  public ws$: Observable<VisionUpdate | VisionMsg>;
}
