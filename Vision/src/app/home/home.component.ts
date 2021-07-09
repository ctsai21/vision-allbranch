import { Component, OnInit } from '@angular/core';
import { DsnService } from '../dsn.service';

import { timer } from 'rxjs';
import { mergeMap } from 'rxjs/operators';

@Component({
  selector: 'app-home',
  templateUrl: './home.component.html',
  styleUrls: ['./home.component.scss']
})
export class HomeComponent implements OnInit {
  public stations: any[];
  public selectedStreamType: string = 'telemetry';
  public displayName: string = 'Telemetry';
  public streamTypes = [
    { display_name: 'Telemetry', tooltip: '', icon: 'trending_up', value: 'telemetry', selected: false },
    { display_name: 'Tracking', tooltip: '', icon: 'my_location', value: 'tracking', selected: false },
  ];

  constructor(private dsn: DsnService) { }

  ngOnInit() {
    timer(0, 10000).pipe(
      mergeMap(() => this.dsn.getStations())
    ).subscribe(data => this.stations = Object.keys(data).map(idx => data[idx]));
  }

  getDataRouteIndex(index: number, station: any) {
    return station.id;
  }

  selectStreamType(type: string, name: string) {
    this.selectedStreamType = type;
    this.displayName = name;
  }

  debug(obj: any) {
    return JSON.stringify(obj);
  }

}
