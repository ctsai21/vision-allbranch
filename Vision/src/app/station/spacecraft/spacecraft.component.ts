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
  public spacecraft: Spacecraft = {id: '', name: ''};
  public scid: string;
  public sid: string;
  public filteredStreamList = [];
  public filterList = [
    { type: 'stream_type', display_name: 'TELEMETRY', value: 'telemetry', checked: false },
    { type: 'stream_type', display_name: 'TRACKING', value: 'tracking', checked: false },
    { type: 'data_route', display_name: 'COMPLETE', value: 'complete', checked: false },
    { type: 'data_route', display_name: 'EXPEDITED', value: 'expedited', checked: false },
    { type: 'data_route', display_name: 'HSF', value: 'hsf', checked: false },
    { type: 'msg_type', display_name: 'TELEMETRY CAPTURE', value: 'tlmCapSeries', checked: false },
    { type: 'msg_type', display_name: 'TELEMETRY COMPLETE DELIVERY', value: 'tlmCompleteDlvSeries', checked: false },
    { type: 'msg_type', display_name: 'TELEMETRY TIMELY DELIVERY', value: 'tlmTimelyDlvSeries', checked: false },
    { type: 'msg_type', display_name: 'TRACKING CAPTURE', value: 'trkCapSeries', checked: false },
    { type: 'msg_type', display_name: 'TRACKING COMPLETE DELIVERY', value: 'trkCompleteDlvSeries', checked: false },
    { type: 'msg_type', display_name: 'TRACKING TIMELY DELIVERY', value: 'trkTimelyDlvSeries', checked: false },
  ]

  constructor(private dsn: DsnService, private route: ActivatedRoute) {}

  getStreamIndex(stream) {
    return stream.stream_id;
  }

  onChange() {
    const selectedFilters = this.filterList.filter(filter => filter.checked);
    if (selectedFilters.length) {
      this.filteredStreamList = this.spacecraft.streams.filter(stream => {
        for (let i = 0; i < selectedFilters.length; i++) {
          if (stream[selectedFilters[i].type] === selectedFilters[i].value) {
            return true;
          }
        };
        return false;
      });
    } else {
      this.filteredStreamList = this.spacecraft.streams;
    }
  }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      this.sid = params.get('sid');
      this.scid = params.get('scid');
      this.dsn.getSpacecraft(this.scid).subscribe((data: Spacecraft)=>{
        this.spacecraft = data;
        this.filteredStreamList = data.streams;
        console.debug('spacecraft %s:', this.scid, data);
      });
    });
  }

  ngOnDestroy() {
  }
}
