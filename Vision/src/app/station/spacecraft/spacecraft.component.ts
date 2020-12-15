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
      parsedId.push('STREAM TYPE: TELEMETRY');
      parsedId.push('DSS ID: ' + idArray[2]);
      parsedId.push('EQUIP ID: ' + idArray[3]);
      parsedId.push('VS ID: ' + idArray[4]);
      parsedId.push('VC ID: ' + idArray[5]);
      parsedId.push('PC ID: ' + idArray[6]);
    } else {
      parsedId.push('STREAM TYPE: TRACKING');
      parsedId.push('DSS ID: ' + idArray[2]);
      parsedId.push('TYPE: ' + idArray[3]);
      parsedId.push('SUBTYPE: ' + idArray[4].toUpperCase());
      parsedId.push('CHANNEL: ' + idArray[5]);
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
