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
  stations: any[];

  constructor(private dsn: DsnService) { }

  ngOnInit() {
    timer(0, 10000).pipe(
      mergeMap(() => this.dsn.getStations())
    ).subscribe(data => this.stations = Object.keys(data).map(idx => data[idx]));
  }

  getDataRouteIndex(index: number, station: any) {
    return station.id;
  }

  debug(obj: any) {
    return JSON.stringify(obj);
  }

}
