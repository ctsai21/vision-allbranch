import { Component, OnInit, OnDestroy, ViewChild } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { MatChip, MatChipList } from '@angular/material/chips';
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
    {
      display_type: 'Stream Type',
      class: 'filter-stream-type',
      filters: [
        { type: 'stream_type', display_name: 'TELEMETRY', value: 'telemetry', selected: false },
        { type: 'stream_type', display_name: 'TRACKING', value: 'tracking', selected: false },
      ]
    },
    {
      display_type: 'Capture or Delivery',
      class: 'filter-capture-delivery',
      filters: [
        { type: 'cap_or_dlv', display_name: 'CAPTURE', value: 'capture', selected: false },
        { type: 'cap_or_dlv', display_name: 'DELIVERY', value: 'delivery', selected: false },
      ]
    },
    {
      display_type: 'Data Route',
      class: 'filter-data-route',
      filters: [
        { type: 'data_route', display_name: 'HSF', value: 'hsf', selected: false },
        { type: 'data_route', display_name: 'HRLL', value: 'hrll', selected: false },
        { type: 'data_route', display_name: 'CFDP', value: 'cfdp', selected: false },
        { type: 'data_route', display_name: 'EXPEDITED', value: 'expedited', selected: false },
        { type: 'data_route', display_name: 'COMPLETE', value: 'complete', selected: false },
        { type: 'data_route', display_name: 'OFFLINE', value: 'offline', selected: false },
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

  toggleFilter(chip: MatChip, filter: any) {
    chip.toggleSelected();
    filter.selected = chip.selected;
    this.onFilterChange();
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
