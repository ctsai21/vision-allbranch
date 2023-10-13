import { Component, OnInit } from '@angular/core';
import { FormControl, FormGroup, Validators } from '@angular/forms';
import { DsnService } from '../dsn.service';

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
  public tlmPChannel: string | null;
  public tlmVChannel: string | null;
  public tlmVStream: string | null;
  public tlmDBand: string | null;
  public trackChannel: string | null;
  public trackType: string | null;
  public trackSubtype: string | null;
  public filterReset: boolean;
  public inProgress: boolean = false;
  public streamList;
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

  private selectedFilters = {};

  constructor(private dsn: DsnService) { }

  onFilterSelectorChanged(filters: any[]) {
    this.selectedFilters = {};
    for (const filter of filters) {
      if (this.selectedFilters[filter.type]) {
        this.selectedFilters[filter.type].push(filter.value);
      } else {
        this.selectedFilters[filter.type] = [filter.value];
      }
    }
    for (const filterType in this.selectedFilters) {
      this.selectedFilters[filterType] = this.selectedFilters[filterType].join(',');
    }
  }

  search() {
    const startDate = this.rangeFormGroup.get('start').value
    const endDate = this.rangeFormGroup.get('end').value
    if (startDate && endDate) {
      this.inProgress = true;
      this.streamList = [];
      let searchParams = {
        ...this.selectedFilters,
        start_date: startDate.toISOString(),
        end_date: endDate.toISOString(),
      }
      if (this.stId) {
        searchParams['st_id'] = this.stId;
      }
      if (this.scId) {
        searchParams['sc_id'] = this.scId;
      }
      if (this.dss) {
        searchParams['dss'] = this.dss;
      }
      if (this.tlmPChannel) {
        searchParams['pc_id'] = this.tlmPChannel;
      }
      if (this.tlmVChannel) {
        searchParams['vc_id'] = this.tlmVChannel;
      }
      if (this.tlmVStream) {
        searchParams['vs_id'] = this.tlmVStream;
      }
      if (this.tlmDBand) {
        searchParams['dl_band'] = this.tlmDBand;
      }
      if (this.trackChannel) {
        searchParams['trk_channel'] = this.trackChannel;
      }
      if (this.trackType) {
        searchParams['trk_type'] = this.trackType;
      }
      if (this.trackSubtype) {
        searchParams['trk_subtype'] = this.trackSubtype;
      }
      this.dsn.searchStreams(searchParams).subscribe(streamList => {
        this.inProgress = false;
        this.streamList = streamList;
      });
    }
  }

  clear() {
    this.rangeFormGroup.reset()
    this.filterReset = true;
    this.stId = '';
    this.scId = '';
    this.dss = '';
    this.tlmPChannel = '';
    this.tlmVChannel = '';
    this.tlmVStream = '';
    this.tlmDBand = '';
    this.trackChannel = '';
    this.trackType = '';
    this.trackSubtype = '';
    this.streamList = [];
  }

  ngOnInit(): void {
  }

}
