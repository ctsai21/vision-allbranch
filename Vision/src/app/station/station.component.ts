import { Component, OnInit } from '@angular/core';

import { ActivatedRoute } from '@angular/router';

import { DsnService } from '../dsn.service';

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
      this.dsn.getStation(this.sid).subscribe((data: { scid: [], spacecraft: []}) => {
        this.station = data;
        console.log('station %s:', this.sid, data);
        this.station.spacecraft = [];
        if (this.station.scid) {
          this.station.scid.forEach(scid => {
            this.dsn.getSpacecraft(scid).subscribe(data => {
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
  public station = {scid: [], spacecraft: []};

}
