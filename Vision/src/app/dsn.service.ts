import { Injectable } from '@angular/core';
import { filter, map } from 'rxjs/operators';
import { HttpClient, HttpParams } from '@angular/common/http';
import { environment } from '../environments/environment';

import { VisionSocketService } from './vision-socket.service';
import { VisionUpdate } from './vision-socket.model';
import { Spacecraft } from './spacecraft.model';

const REST_BASE = (environment.production? 'https://' : 'http://')+location.host+'/fovea/';

@Injectable({
  providedIn: 'root'
})
export class DsnService {
  constructor(private visionSocket: VisionSocketService, private http: HttpClient) {
    visionSocket.ws$.subscribe((msg:VisionUpdate) => {
      if (msg.channel) {
        if (!this.store.get(msg.channel)) {
          this.store.set(msg.channel, {
            max_latency: [],
            avg_latency: [],
            min_latency: [],
            bit_rate: [],
            record_count: []
          });
        }
        this.store.get(msg.channel)[msg.data.telem_type].push(msg.data);
      }
    });
  }

  public subscribeToChannel(channel: string) {
    console.log('Subscribing to %s...', channel);
    this.visionSocket.subscribeToChannel(channel);
    this.store$[channel] = this.visionSocket.ws$.pipe(
      filter((msg:VisionUpdate) => msg.channel === channel)
    );
    this.getStream(channel).subscribe(data => {
      if (!data.hasOwnProperty('error')) {
        this.store.set(channel, data);
      }
    });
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

  public getStream(streamId: string) {
    return this.http.get(REST_BASE + 'stream/' + streamId);
  }

  public getStation(sid: string) {
    return this.http.get(REST_BASE + 'station/' + sid);
  }

  public getStations() {
    return this.http.get(REST_BASE + 'stations');
  }

  public searchStreams(searchParams) {
    const params = new HttpParams({ fromObject: searchParams });
    return this.http.get(REST_BASE + 'streams', { params: params });
  }

  store: Map<string, {}> = new Map();
  store$ = {};

  utcOffsetMin: number;
}
