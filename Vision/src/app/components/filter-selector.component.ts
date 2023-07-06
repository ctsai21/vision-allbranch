import { Component, Output, EventEmitter, Input, SimpleChanges } from '@angular/core';

@Component({
  selector: 'filter-selector',
  templateUrl: './filter-selector.component.html',
  styleUrls: ['./filter-selector.component.scss']
})
export class FilterSelectorComponent {
  @Input() filterReset: boolean;
  @Output() filterChange = new EventEmitter();
  @Output() filterResetChange = new EventEmitter();

  public filterList = [
    {
      display_type: 'Stream Type',
      color: 'primary',
      filters: [
        { type: 'stream_type', display_name: 'Telemetry', tooltip: '', icon: 'trending_up', value: 'telemetry', selected: true },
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
        { type: 'data_route', display_name: 'HSF', tooltip: 'Human Spaceflight; Grade 1 - Online Timely', value: 'hsf', selected: false },
        { type: 'data_route', display_name: 'HRLL', tooltip: 'High Rate, Low Latency; Grade 1 - Online Timely', value: 'hrll', selected: false },
        { type: 'data_route', display_name: 'Expedited', tooltip: 'Expedited; Grade 1 - Online Timely', value: 'expedited', selected: false },
        { type: 'data_route', display_name: 'CFDP', tooltip: 'CCSDS File Delivery Protocol; Grade 2 - Online Complete', value: 'cfdp', selected: false },
        { type: 'data_route', display_name: 'Complete', tooltip: 'Complete; Grade 2 - Online Complete', value: 'complete', selected: false },
        { type: 'data_route', display_name: 'Offline', tooltip: 'Offline; Grade 3 - Offline Complete', value: 'offline', selected: false },
      ]
    },
  ]

  constructor() { }

  clearSelectedFilters() {
    for (let i = 0; i < this.filterList.length; i++) {
      for (let j = 0; j < this.filterList[i].filters.length; j++) {
        const filter = this.filterList[i].filters[j];
        if (filter.selected) {
          filter.selected = false;
        }
      }
    }
    this.filterChange.emit([]);
    this.filterResetChange.emit(false);
  }

  toggleFilter(checked: boolean, filter: any) {
    filter.selected = checked;
    let selectedFilters = [];
    for (let i = 0; i < this.filterList.length; i++) {
      const filters = this.filterList[i].filters;
      selectedFilters = selectedFilters.concat(filters.filter(filter => filter.selected));
    }
    this.filterChange.emit(selectedFilters);
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes.filterReset.currentValue) {
      this.clearSelectedFilters();
    }
  }

}
