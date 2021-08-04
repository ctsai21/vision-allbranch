import { Component, OnInit, OnDestroy } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { DsnService } from '../../dsn.service';
import { Spacecraft } from '../../spacecraft.model';
import { Stream } from '../../stream.model';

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
  public filteredStreamList: any[] = [];

  private priorityList: any = {
    hsf: 1,
    hrll: 2,
    expedited: 3,
    cfdp: 4,
    complete: 5,
    offline: 6,
  };
  private selectedFilters: any[] = [
    {
      type: 'stream_type',
      display_name: 'Telemetry',
      tooltip: '',
      icon: 'trending_up',
      value: 'telemetry',
      selected: true,
    }
  ];

  constructor(private dsn: DsnService, private route: ActivatedRoute) {}

  getStreamIndex(stream) {
    return stream.stream_id;
  }

  filterStreams() {
    if (this.selectedFilters.length) {
      this.filteredStreamList = this.spacecraft.streams.filter(stream => {
        const typesFound = {};
        for (let i = 0; i < this.selectedFilters.length; i++) {
          const filterType = this.selectedFilters[i].type;
          if (!typesFound.hasOwnProperty(filterType)) {
            typesFound[filterType] = false;
          }
          if (stream[filterType] === this.selectedFilters[i].value) {
            typesFound[filterType] = true;
          }
        }
        for (const filterType in typesFound) {
          if (!typesFound[filterType]) {
            return false;
          }
        }
        return true;
      });
    } else {
      this.filteredStreamList = this.spacecraft.streams;
    }
  }

  onFilterChanged(filters: any[]) {
    this.selectedFilters = filters;
    this.filterStreams();
  }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      this.sid = params.get('sid');
      this.scid = params.get('scid');
      this.dsn.getSpacecraft(this.scid).subscribe((data: Spacecraft) => {
        this.spacecraft = data;
        this.spacecraft.streams = this.spacecraft.streams
          .filter((stream: Stream) => {
            return stream.msg_src.split('@')[1].toLowerCase() === this.sid;
          })
          .map((stream: Stream) => {
            stream.priority = this.priorityList[stream.data_route];
            return stream;
          })
          .sort((a, b) => a.priority - b.priority);
        this.filterStreams();
        console.debug('spacecraft %s:', this.scid, data);
      });
    });
  }

  ngOnDestroy() {
  }
}
