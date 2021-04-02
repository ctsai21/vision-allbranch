import { Component, OnInit, OnDestroy, ViewChild } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { MatButtonToggle } from '@angular/material/button-toggle';
import { MatChip, MatChipList } from '@angular/material/chips';
import { DsnService } from '../../dsn.service';
import { Spacecraft } from '../../spacecraft.model';
import { filter } from 'rxjs/operators';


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
    {
      display_type: 'Stream Type',
      color: 'primary',
      filters: [
        { type: 'stream_type', display_name: 'Telemetry', tooltip: '', icon: 'trending_up', value: 'telemetry', selected: false },
        { type: 'stream_type', display_name: 'Tracking', tooltip: '', icon: 'my_location', value: 'tracking', selected: false },
      ]
    },
    {
      display_type: 'Capture or Delivery',
      color: 'accent',
      filters: [
        { type: 'cap_or_dlv', display_name: 'Capture', tooltip: '', value: 'capture', selected: false },
        { type: 'cap_or_dlv', display_name: 'Delivery', tooltip: '', value: 'delivery', selected: false },
      ]
    },
    {
      display_type: 'Data Route',
      color: 'primary',
      filters: [
        { type: 'data_route', display_name: 'HSF', tooltip: 'Human Spaceflight', value: 'hsf', selected: false },
        { type: 'data_route', display_name: 'HRLL', tooltip: 'High Rate, Low Latency', value: 'hrll', selected: false },
        { type: 'data_route', display_name: 'Expedited', tooltip: '', value: 'expedited', selected: false },
        { type: 'data_route', display_name: 'CFDP', tooltip: 'CCSDS File Delivery Protocol', value: 'cfdp', selected: false },
        { type: 'data_route', display_name: 'Complete', tooltip: '', value: 'complete', selected: false },
        { type: 'data_route', display_name: 'Offline', tooltip: '', value: 'offline', selected: false },
      ]
    },
  ]

  constructor(private dsn: DsnService, private route: ActivatedRoute) {}

  getStreamIndex(stream) {
    return stream.stream_id;
  }

  onFilterChange() {
    let selectedFilters = [];
    for (let i = 0; i < this.filterList.length; i++) {
      const filters = this.filterList[i].filters;
      selectedFilters = selectedFilters.concat(filters.filter(filter => filter.selected));
    }
    if (selectedFilters.length) {
      this.filteredStreamList = this.spacecraft.streams.filter(stream => {
        const typesFound = {};
        for (let i = 0; i < selectedFilters.length; i++) {
          const filterType = selectedFilters[i].type;
          if (!typesFound.hasOwnProperty(filterType)) {
            typesFound[filterType] = false;
          }
          if (stream[filterType] === selectedFilters[i].value) {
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

  filterChanged(cl: MatChipList) {
    console.log(cl.selected);
  }

  toggleFilter(checked: boolean, filter: any) {
    filter.selected = checked;
    this.onFilterChange();
  }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      this.sid = params.get('sid');
      this.scid = params.get('scid');
      this.dsn.getSpacecraft(this.scid).subscribe((data: Spacecraft)=>{
        this.spacecraft = data;
        this.filteredStreamList = data.streams;
        this.onFilterChange();
        console.debug('spacecraft %s:', this.scid, data);
      });
    });
  }

  ngOnDestroy() {
  }
}
