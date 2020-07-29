import { Injectable } from '@angular/core';
import { filter, map } from 'rxjs/operators';
import { HttpClient } from '@angular/common/http';

import * as Stations from '../assets/stations.json';
import { VisionSocketService } from './vision-socket.service';
import { VisionUpdate, VisionDatum } from './vision-socket.model';
import { Spacecraft } from './spacecraft.model';

const REST_BASE = 'http://localhost:9090/';

@Injectable({
  providedIn: 'root'
})
export class DsnService {
  constructor(private visionSocket: VisionSocketService, private http: HttpClient) {
    visionSocket.ws$.subscribe((msg:VisionUpdate) => {
      if (msg.channel) {
        if (!this.store.get(msg.channel)) {
          this.store.set(msg.channel, []);
        }
        this.processTimestamp(msg.data);
        this.store.get(msg.channel).push(msg.data);
      }
    });
  }

  private processTimestamp(datum: VisionDatum) {
    /**
     * Convert seconds to milliseconds and add UTC offset.
     */

    datum.msg_time *= 1000;
    if (typeof this.utcOffsetMin === 'undefined') {
      const localTime = new Date();
      this.utcOffsetMin = localTime.getTimezoneOffset();
      const utcTime = new Date(datum.msg_time);
      console.log(
        'datum.msg_time: %.2d/%.2d %.2d:%.2d\nlocalTime: %.2d/%.2d %.2d:%.2d\nutcOffset:%d',
        utcTime.getMonth(), utcTime.getDate(),
        utcTime.getHours(), utcTime.getMinutes(),
        localTime.getMonth(), localTime.getDate(),
        localTime.getHours(), localTime.getMinutes(),
        this.utcOffsetMin
      );
      // this is a temp hack
      this.utcOffsetMin -= 60;
    }
    datum.msg_time -= this.utcOffsetMin * 60 * 1000;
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
    return this.http.get(REST_BASE + 'spacecraft/' + scid).pipe(
      map((data: Spacecraft) => {
        if (!data.display_name) {
          data.display_name = data.name.toUpperCase();
        }
        return data;
      })
    );
  }

  public getStation(sid: string) {
    return this.http.get(REST_BASE + 'station/' + sid);
  }

  public getStations() {
    return this.http.get(REST_BASE + 'stations');
  }

  store: Map<string, VisionDatum[]> = new Map();
  store$ = {};

  utcOffsetMin: number;
}
