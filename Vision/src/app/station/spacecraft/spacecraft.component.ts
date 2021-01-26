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

  getSeriesType(series: string) {
    if ( series.toLowerCase().includes('dlvseries') )
      return 'DELIVERY';
    else if ( series.toLowerCase().includes('capseries') )
      return 'CAPTURE';
    else
      return 'unknown';
  }

  parseStreamId(streamId: string) {
    const idArray = streamId.split('.');
    let parsedId = [];
    let streamType = idArray[0]
    if (streamType === 'tlm') {
      parsedId = [
        idArray[10].toUpperCase()
        + ' TELEMETRY '
        + this.getSeriesType(idArray[12]),
        'SC ' + idArray[1],
        'DSS ' + idArray[3],
        'CHAN: ' + idArray[4],
        'VS ' + idArray[5],
        'VC ' + idArray[6],
        'PC ' + idArray[7],
        idArray[8].toUpperCase() + ' BAND'
      ]
    } else {
      parsedId = [
        idArray[7].toUpperCase()
        + ' TRACKING '
        + this.getSeriesType(idArray[9]),
        'SC ' + idArray[1],
        'DSS ' + idArray[3],
        'Type ' + idArray[4],
        'Subtype ' + idArray[5].toUpperCase(),
        'Channel ' + idArray[6]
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
