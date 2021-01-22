import { Component, OnInit, OnDestroy, ViewChild } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { DsnService } from '../../dsn.service';
import { Spacecraft } from '../../spacecraft.model';

export interface SpacecraftRoute {
  sid: string,
  scid: string
}

@Component({
  selector: 'app-spacecraft',
  templateUrl: './spacecraft.component.html',
  styleUrls: ['./spacecraft.component.scss'],
  host: { 'class': 'main-content' }
})
export class SpacecraftComponent implements OnInit, OnDestroy {
  constructor(private dsn: DsnService, private route: ActivatedRoute) {}

  getStreamIndex(streamId: string) {
    return streamId;
  }

  parseStreamId(streamId: string) {
    const idArray = streamId.split('.');
    let parsedId = [];
    let streamType = idArray.length === 8 ? 'tlm' : 'trk';
    // Parse telemtry stream ID if ID has 8 parts
    // else parse tracking stream ID
    if (streamType === 'tlm') {
      parsedId = [
        'STREAM TYPE: TELEMETRY',
        'SPACECRAFT ID: ' + idArray[0],
        'DSS ID: ' + idArray[2],
        'EQUIP ID: ' + idArray[3],
        'VS ID: ' + idArray[4],
        'VC ID: ' + idArray[5],
        'PC ID: ' + idArray[6],
        'SERIES: ' + idArray[7].toUpperCase()
      ]
    } else {
      parsedId = [
        'STREAM TYPE: TRACKING',
        'SPACECRAFT ID: ' + idArray[0],
        'DSS ID: ' + idArray[2],
        'TYPE: ' + idArray[3],
        'SUBTYPE: ' + idArray[4].toUpperCase(),
        'CHANNEL: ' + idArray[5],
        'SERIES: ' + idArray[6].toUpperCase()
      ]

    }
    return parsedId.join(' | ')
  }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      this.sid = params.get('sid');
      this.scid = params.get('scid');
      this.dsn.getSpacecraft(this.scid).subscribe((data: Spacecraft)=>{
        this.spacecraft = data;
        console.debug('spacecraft %s:', this.scid, data);
      });
    });
  }

  ngOnDestroy() {
  }

  public spacecraft: Spacecraft = {id: '', name: ''};
  public scid: string;
  public sid: string;
}
