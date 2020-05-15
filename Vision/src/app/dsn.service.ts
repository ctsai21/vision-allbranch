import { Injectable } from '@angular/core';
import { filter } from 'rxjs/operators';
import { HttpClient } from '@angular/common/http';

import * as Stations from '../assets/stations.json';
import { VisionSocketService } from './vision-socket.service';
import { VisionUpdate } from './vision-socket.model';

@Injectable({
  providedIn: 'root'
})
export class DsnService {
  constructor(private visionSocket: VisionSocketService, private http: HttpClient) {
    console.log(Stations);
    visionSocket.ws$.subscribe((msg:VisionUpdate) => {
      if (msg.channel) {
        if (!this.store.get(msg.channel)) {
          this.store.set(msg.channel, []);
        }
        this.store.get(msg.channel).push(msg.data);
      }
    });
  }

  public subscribeToChannel(channel: string) {
    console.log('Subscribing to %s...', channel);
    this.visionSocket.subscribeToChannel(channel);
    this.store$[channel] = this.visionSocket.ws$.pipe(
      filter((msg:VisionUpdate) => msg.channel === channel)
    );
  }

  public unsubscribeFromChannel(channel: string) {
    console.log('Unsubscribing from %s...', channel);
    this.visionSocket.unsubscribeFromChannel(channel);
  }

  public getSpacecraft(scid: string) {
    return this.http.get('http://localhost:9090/spacecraft/' + scid);
  }

  public getStation(sid: string) {
    return this.http.get('http://localhost:9090/station/' + sid);
  }

  store: Map<string, number[][]> = new Map();
  store$ = {};
}
