import { Component, OnInit } from '@angular/core';
import { FormControl, FormGroup, Validators } from '@angular/forms';

@Component({
  selector: 'history',
  templateUrl: './history.component.html',
  styleUrls: ['./history.component.scss']
})
export class HistoryComponent implements OnInit {
  public startDate: string | null;
  public endDate: string | null;
  public scId: string | null;
  public dss: string | null;
  public channel: string | null;
  public tlmVStream: string | null;
  public tlmVChannel: string | null;
  public trackType: string | null;
  public trackSubtype: string | null;
  public filterReset: boolean;
  public rangeFormGroup = new FormGroup({
    start: new FormControl(null, Validators.required),  
    end: new FormControl(null, Validators.required)  
  })

  private selectedFilters: any[];

  constructor() { }

  onFilterSelectorChanged(filters: any[]) {
    this.selectedFilters = filters;
    if (this.filterReset) {
      this.filterReset = false;
    }
    filters.map((filter) => {
      if (filter.selected) {
        console.log(filter.display_name)
      }
    });
  }

  search() {
    console.log(this.rangeFormGroup.get('start').value)
    console.log(this.rangeFormGroup.get('end').value)
  }

  clear() {
    this.rangeFormGroup.reset()
    this.filterReset = true;
    this.scId = '';
    this.dss = '';
    this.channel = '';
    this.tlmVStream = '';
    this.tlmVChannel = '';
    this.trackType = '';
    this.trackSubtype = '';
  }

  ngOnInit(): void {
  }

}
