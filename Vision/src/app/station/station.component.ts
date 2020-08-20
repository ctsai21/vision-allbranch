import { Component, OnInit } from '@angular/core';

import { ActivatedRoute } from '@angular/router';

import { DsnService } from '../dsn.service';
import { Spacecraft } from '../spacecraft.model';
import { Station } from '../station.model';

@Component({
  selector: 'app-station',
  templateUrl: './station.component.html',
  styleUrls: ['./station.component.scss'],
  host: { 'class': 'main-content' }
})
export class StationComponent implements OnInit {

  constructor(private dsn: DsnService, private route: ActivatedRoute) { }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      this.sid = params.get('sid');
      this.dsn.getStation(this.sid).subscribe((data: Station) => {
        this.station = data;
        console.debug('station %s:', this.sid, data);
        this.station.spacecraft = [];
        if (this.station.scid) {
          Array.isArray(this.station.scid) || this.station.scid == [this.station.scid];
          this.station.scid.forEach(scid => {
            this.dsn.getSpacecraft(scid).subscribe((data: Spacecraft) => {
              if (typeof data.operator === 'undefined') {
                data.operator = [];
              }
              this.station.spacecraft.push(data);
            });
          });
        }
        
      });
    });
  }

  getSpacecraftIndex(sc: {id: string}) {
    return sc.id;
  }

  public sid: string;
  public station: Station = {name: '', scid: [], spacecraft: []};

}
