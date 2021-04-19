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
  public stId: string | null;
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
  public latencyTypes: any[] = [
    {
      type: 'avg_latency',
      title: { text: "Avg Latency", align: "left", style: { fontSize: "16px" }},
      yaxis: { title: { text: "seconds" }},
      series: [],
    },
    {
      type: 'min_latency',
      title: { text: "Min Latency", align: "left", style: { fontSize: "16px" }},
      yaxis: { title: { text: "seconds" }},
      series: [],
    },
    {
      type: 'max_latency',
      title: { text: "Max Latency", align: "left", style: { fontSize: "16px" }},
      yaxis: { title: { text: "seconds" }},
      series: [],
    },
  ];
  public chartTypes: any[] = [
    {
      type: 'bit_rate',
      title: { text: "Bit Rate", align: "left", style: { fontSize: "16px" }},
      yaxis: { title: { text: "bps" }},
      series: [],
    },
    {
      type: 'record_count',
      title: { text: "Record Count", align: "left", style: { fontSize: "16px" }},
      yaxis: { title: { text: "records per min" }},
      series: [],
    },
  ];
  public chartOptions = {
    chart: {
      height: 350,
      type: "line",
    },
    xaxis: {
      type: "datetime",
      datetimeUTC: true,
    },
    tooltip: {
      x: { format: 'yyyy MMM dd HH:mm' }
    },
    colors: ['#483D8B'],
    dataLabels: { enabled: false },
    stroke: {
      width: 1,
      curve: "straight",
    },
    fill: {
      type: "solid",
    },
    theme: {
      mode: "light"
    }
  };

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
    this.stId = '';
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
