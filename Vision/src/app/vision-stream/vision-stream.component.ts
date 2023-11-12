import { Component, OnInit, Input, SimpleChanges } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { StorageService } from '../local-storage.service';
import { VisionUpdate, VisionDatum } from '../vision-socket.model';
import { Stream } from '../stream.model';
import { StreamService } from '../stream.service';

const LS_THEME_SELECTION = 'theme.selection';
const ONE_HOUR = 3600000;
//var test = 'nicole';

@Component({
  selector: 'vision-stream',
  templateUrl: './vision-stream.component.html',
  styleUrls: ['./vision-stream.component.scss']
})
export class VisionStreamComponent implements OnInit {
  private subscriptions = new Map<string, Subscription>();
  private max_latency = 0;
  private min_max_latency;
  private chartLastX = 0;
  private isRangeLimited = false;
  public data = {};

  /*
   * chartOptions is initially setup for latency graphs... It gets 
   * modified for single series charts during initCharts()
   */
  public chartOptions = {
    title: {
      text: "Latencies",
      align: "left",
      style: {
        fontSize: "16px"
      }
    },
    series: [],
    chart: {
      id: undefined,
      foreColor: "#373d3f",
      height: 400,
      type: "line",
      events: {
        beforeResetZoom: () => {
          return {
            xaxis: {
              min: this.isRangeLimited ? this.chartLastX - ONE_HOUR : undefined,
              max: this.isRangeLimited ? this.chartLastX : undefined
            }
          }
        }
      },
      toolbar: {
        export: {
          csv: {
            filename: undefined,
            headerCategory: 'timestamp',
            dateFormatter(timestamp) {
              // 2022-10-27 22:57:41.296
              // Directly sortable and Excel will detect it as a timestamp
              var ts = new Date(timestamp).toISOString().slice(0,-1).replace('T', ' ');
              return ts;
            }
          },
          png: {
            filename: undefined,
          },
          svg: {
            filename: undefined,
          }
        }
      }
    },
    grid: {
      borderColor: '#90A4AE'
    },
    xaxis: {
      min: undefined,
      max: undefined,
      type: "datetime",
      datetimeUTC: true,
      tooltip: { enabled: false },
      range: undefined
    },
    yaxis: {
      title: {
        text: "seconds"
      }
    },
    tooltip: {
      x: {
        format: 'yyyy MMM dd HH:mm'
      },
      theme: 'light'
    },
    colors: [
      '#006db0',
      '#676767',
      '#87cefa'
    ],
    dataLabels: {
      enabled: false
    },
    stroke: {
      width: 1,
      curve: "straight"
    },
    markers: {
      size: 2,
      strokeColors: '#dcdcdc',
      strokeWidth: 1
    },
    fill: {
      type: "gradient",
      gradient: {
        type: "vertical",
        colorStops:
        [
          [
            {
              offset: 0,
              color: "#006db0",
              opacity: 1
            },
            {
              offset: 70,
              color: "#006db0",
              opacity: 1
            }
          ],
          [
            {
              offset: 0,
              color: "#676767",
              opacity: 1
            },
            {
              offset: 70,
              color: "#676767",
              opacity: 1
            }
          ],
          [
            {
              offset: 0,
              color: "#87cefa",
              opacity: 1
            },
            {
              offset: 70,
              color: "#87cefa",
              opacity: 1
            }
          ]
        ],
        opacityFrom: 1,
        opacityTo: 1,
        shade: "dark",
        shadeIntensity: 1
      }
    },
    theme: {
      mode: "light"
    }
  };

  constructor(private dsn: DsnService, private stream: StreamService, private storage: StorageService) { }

  /* adds new data to the graphs */
  private updateChannel(datum: VisionDatum) {
    let newDataPoint = { x: new Date(datum.msg_time), y: datum.data };
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if (datum.telem_type === this.chartOptions.series[i].name) {
        this.chartOptions.series[i].data.push(newDataPoint);
        this.chartOptions.series = [...this.chartOptions.series];

        this.checkRange(i);

        if (datum.telem_type === "max_latency")
          this.checkLatency(datum.data);

        break
      }
    }
  }

  /* checks if the range needs to be adjusted and handles appropriately */
  private checkRange (seriesIndex: number) {
    let firstIndex    = 0
    let seriesFirstX  = this.chartOptions.series[seriesIndex].data[firstIndex].x
    let lastIndex     = this.chartOptions.series[seriesIndex].data.length - 1
    let seriesLastX   = this.chartOptions.series[seriesIndex].data[lastIndex].x

    if ( seriesLastX > this.chartLastX ) {
      this.chartLastX  = seriesLastX
      if ( this.isRangeLimited || (seriesLastX - seriesFirstX > ONE_HOUR) ) {
        this.isRangeLimited = true
        this.chartOptions.xaxis = {
          min: this.chartLastX - ONE_HOUR,
          max: this.chartLastX,
          type: "datetime",
          datetimeUTC: true,
          tooltip: { enabled: false },
          range: undefined
        }
      }
    }
  }

  /* checks if the new data point is latent or near-latent and handles appropriately */
  private checkLatency (value: number) {
    if (!this.min_max_latency || value < this.min_max_latency) this.min_max_latency = value;
    if (this.stream.isLatent(this.route, value)) {
      if (value > this.max_latency) {
        this.max_latency = value;
        let offset = this.stream.getLatentOffset(this.route, this.min_max_latency, this.max_latency)
        this.setGradient(offset, "#d50000"); //red
      }
    }
    else if (this.stream.isNearLatent(this.route, value)) {
      if (value > this.max_latency) {
        this.max_latency = value;
        let offset = this.stream.getLatentOffset(this.route, this.min_max_latency, this.max_latency)
        this.setGradient(offset, "#FFAA00"); //orange
      }
    }
  }

  private setFilename() {
    var scid = 'sc'+this.streamInfo.sc_id;
    var dss_id = 'dss'+this.streamInfo.dss_id;
    var start_time = this.streamInfo.start_time;

    start_time = start_time.replace(/:/g,'-').slice(0,19);

    var filename = [scid, dss_id, start_time];

    this.chartOptions.chart.id = filename.join('-');
  }


  /* sets the gradient color based on latency */
  private setGradient(newOffset: number, newColor: string) {
    if (this.storage.get(LS_THEME_SELECTION) === 'dark') {
      var colorMaxLatency = "#87cefa";
      var colorAvgLatency = "#D9D9D9";
      var colorMinLatency = "#006db0";
    }
    else {
      var colorMaxLatency = "#006db0";
      var colorAvgLatency = "#676767";
      var colorMinLatency = "#87cefa";
    }

    this.chartOptions.fill = {
      type: "gradient",
      gradient: {
        type: "vertical",
        colorStops: 
        [
          [
            {
              offset: newOffset - 10,
              color: newColor,
              opacity: 1
            },
            {
              offset: newOffset + 10,
              color: colorMaxLatency,
              opacity: 1
            }
          ],
          [
            {
              offset: 100,
              color: colorAvgLatency,
              opacity: 1
            },
            {
              offset: 100,
              color: colorAvgLatency,
              opacity: 1
            }
          ],
          [
            {
              offset: 100,
              color: colorMinLatency,
              opacity: 1
            },
            {
              offset: 100,
              color: colorMinLatency,
              opacity: 1
            }
          ]
        ],
        opacityFrom: 1,
        opacityTo: 1,
        shade: "dark",
        shadeIntensity: 1
      }
    }
  }

  /* gets all historical data for the stream then loads it */
  private getHistory(channel: string) {
    if (this.dsn.store.get(channel)) {
      let streamData = this.dsn.store.get(channel);
      this.loadHistory(streamData);
    }
    else {
      this.dsn.getStream(channel).subscribe(streamData => {
        if (!streamData.hasOwnProperty('error')) {
          this.loadHistory(streamData);
        }
      });
    }
  }

  /* populates the chart with historical data */
  private loadHistory(streamData: object) {
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      streamData[this.chartOptions.series[i].name].forEach((datum: VisionDatum) => {
        this.updateChannel(datum);
      });
    }
  }

  /* loads any data if provided as input */
  private loadInputData() {
    for (let i = 0; i < this.inputData.length; i++) {
      const chartData = this.inputData[i].map((datum: VisionDatum) => {
        return { x: new Date(datum.msg_time), y: datum.data };
      });
      this.chartOptions.series[i].data = chartData;
    }
  }

  /* initializes/changes the chart options for the single series charts */
  private initCharts() {
    this.setFilename();
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if ( this.chartOptions.series[i].name === "bit_rate" || this.chartOptions.series[i].name === "record_count" ) {
        // we want these to look a lot different than the latency graphs
        this.chartOptions.colors = ['#483D8B'];
        this.chartOptions.fill.type = "solid";
        this.chartOptions.fill.gradient.colorStops = [];
        switch (this.chartOptions.series[i].name) {
          case "bit_rate":
            this.chartOptions.yaxis.title.text = "bits per second";
            if (this.capOrDlv === "capture")
              this.chartOptions.title.text = "Capture Rate";
            else
              this.chartOptions.title.text = "Delivery Rate";
            break;
          case "record_count":
            this.chartOptions.title.text = "Record Count";
            this.chartOptions.yaxis.title.text = "records per min";
            break;
        }
      }
    }

    if (this.storage.get(LS_THEME_SELECTION) === 'true') { //dark mode
      this.setChartDarkMode(true);
    }
    else {
      this.setChartDarkMode(false);
    }
  }

  private clearChartData() {
    this.chartOptions.series = [];
    this.telemTypes.forEach((tt) => {
      this.chartOptions.series.push({ name: tt, data: [] });
    });
    this.chartOptions.series = [...this.chartOptions.series];
  }

  private subscribeToChannels() {
    this.data = {};
    this.dsn.subscribeToChannel(this.streamId);
    if (!this.subscriptions.has(this.streamId)) {
      this.subscriptions.set(this.streamId, this.dsn.store$[this.streamId].subscribe((upd: VisionUpdate) => {
        this.updateChannel(upd.data);
      }));
    }
  }

  private unsubscribeAll() {
    this.subscriptions.forEach((sub, channel) => {
      sub.unsubscribe();
    });
    this.subscriptions.clear();
  }

  private setChartDarkMode(darkOn: boolean) {
    if (darkOn) {
      this.chartOptions.chart.foreColor = "#dcdcdc";
      this.chartOptions.grid.borderColor = "#464646";
      this.chartOptions.tooltip.theme = 'dark';
      for (let i = 0; i < this.chartOptions.series.length; i++) {
        if ( this.chartOptions.series[i].name === "bit_rate" ) {
          this.chartOptions.colors = ['#a273e6'];
        }
        else if ( this.chartOptions.series[i].name === "record_count" ) {
          this.chartOptions.colors = ['#a273e6'];
        }
        else {
          this.chartOptions.colors = ['#87cefa', '#D9D9D9', '#006db0'];
          this.chartOptions.fill.gradient.colorStops =
          [
            [
              {
                offset: 0,
                color: "#87cefa",
                opacity: 1
              },
              {
                offset: 70,
                color: "#87cefa",
                opacity: 1
              }
            ],
            [
              {
                offset: 0,
                color: "#D9D9D9",
                opacity: 1
              },
              {
                offset: 70,
                color: "#D9D9D9",
                opacity: 1
              }
            ],
            [
              {
                offset: 0,
                color: "#006db0",
                opacity: 1
              },
              {
                offset: 70,
                color: "#006db0",
                opacity: 1
              }
            ]
          ]
        }
      }
    }
    else {
      this.chartOptions.chart.foreColor = "#373d3f";
      this.chartOptions.grid.borderColor = "#90A4AE";
      this.chartOptions.tooltip.theme = 'light';
      for (let i = 0; i < this.chartOptions.series.length; i++) {
        if ( this.chartOptions.series[i].name === "bit_rate" ) {
          this.chartOptions.colors = ['#483D8B'];
        }
        else if ( this.chartOptions.series[i].name === "record_count" ) {
          this.chartOptions.colors = ['#483D8B'];
        }
        else {
          this.chartOptions.colors = ['#006db0', '#676767', '#87cefa'];
          this.chartOptions.fill.gradient.colorStops =
          [
            [
              {
                offset: 0,
                color: "#006db0",
                opacity: 1
              },
              {
                offset: 70,
                color: "#006db0",
                opacity: 1
              }
            ],
            [
              {
                offset: 0,
                color: "#676767",
                opacity: 1
              },
              {
                offset: 70,
                color: "#676767",
                opacity: 1
              }
            ],
            [
              {
                offset: 0,
                color: "#87cefa",
                opacity: 1
              },
              {
                offset: 70,
                color: "#87cefa",
                opacity: 1
              }
            ]
          ]
        }
      }
    }
  }


  ngOnInit() {
    this.storage.localStorage().subscribe( e => {
      if (e.key === LS_THEME_SELECTION) {
        if (e.value === 'true') { //dark mode
          this.setChartDarkMode(true);
        }
        else {
          this.setChartDarkMode(false);
        }
      }
    })
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes.streamId.currentValue !== changes.streamId.previousValue) {
      this.clearChartData();
      this.initCharts();
      if (this.inputData) {
        this.loadInputData();
      } else {
          this.subscribeToChannels();
          this.getHistory(this.streamId);
      }
    }
  }

  ngOnDestroy() {
    if (!this.inputData) {
      this.unsubscribeAll();
    }
  }

  @Input() streamId: string;
  @Input() streamInfo: Stream;
  @Input() capOrDlv: string;
  @Input() route: string;
  @Input() telemTypes: string[];
  @Input() inputData: any[];
}