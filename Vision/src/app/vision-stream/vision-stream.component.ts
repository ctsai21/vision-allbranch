import { Component, OnInit, Input, SimpleChanges } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { VisionUpdate, VisionDatum } from '../vision-socket.model';
import { StreamService } from '../stream.service';

@Component({
  selector: 'vision-stream',
  templateUrl: './vision-stream.component.html',
  styleUrls: ['./vision-stream.component.scss']
})
export class VisionStreamComponent implements OnInit {
  private subscriptions = new Map<string, Subscription>();
  private max_latency = 0;
  private min_max_latency;
  public data = {};
  /*
   * chartOptions is initially setup for latency graphs... It gets 
   * modified for single series charts in initCharts()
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
      height: 400,
      type: "line"
    },
    xaxis: {
      type: "datetime",
      datetimeUTC: true
    },
    yaxis: {
      title: {
        text: "seconds"
      }
    },
    tooltip: {
      x: {
        format: 'yyyy MMM dd HH:mm'
      }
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
      size: 4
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

  constructor(private dsn: DsnService, private stream: StreamService) {}

  /* adds new data to the graphs */
  private updateChannel(datum: VisionDatum) {
    let newDataPoint = { x: new Date(datum.msg_time), y: datum.data };
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if (datum.telem_type === this.chartOptions.series[i].name) {
        this.chartOptions.series[i].data.push(newDataPoint);
        this.chartOptions.series = [...this.chartOptions.series];
        if (datum.telem_type === "max_latency")
          this.checkLatency(datum.data);
      }
    }
  }

  /* checks if the new data point is latent or near-latent and handles appropriately */
  private checkLatency (value: number) {
    let route = this.stream.getDataRoute(this.streamId);
    if (!this.min_max_latency || value < this.min_max_latency) this.min_max_latency = value;
    if (this.stream.isLatent(route, value)) {
      if (value > this.max_latency) {
        this.max_latency = value;
        let offset = this.stream.getLatentOffset(route, this.min_max_latency, this.max_latency)
        this.setGradient(offset, "#d50000"); //red
      }
    }
    else if (this.stream.isNearLatent(route, value)) { 
      if (value > this.max_latency) {
        this.max_latency = value;
        let offset = this.stream.getLatentOffset(route, this.min_max_latency, this.max_latency)
        this.setGradient(offset, "#FFAA00"); //orange
      }
    }
  }

  /* sets the gradient color based on latency */
  private setGradient(newOffset: number, newColor: string) {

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
              color: "#006db0",
              opacity: 1
            }
          ],
          [
            {
              offset: 100,
              color: "#676767",
              opacity: 1
            },
            {
              offset: 100,
              color: "#676767",
              opacity: 1
            }
          ],
          [
            {
              offset: 100,
              color: "#87cefa",
              opacity: 1
            },
            {
              offset: 100,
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
    }
  }

  /* gets 45 minutes of history for active streams then loads it */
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
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if ( this.chartOptions.series[i].name === "bit_rate" || this.chartOptions.series[i].name === "record_count" ) {
        // we want these to look a lot different than the latency graphs
        this.chartOptions.colors = ['#483D8B'];
        this.chartOptions.fill.type = "solid";
        this.chartOptions.fill.gradient.colorStops = [];
        switch (this.chartOptions.series[i].name) {
          case "bit_rate":
            this.chartOptions.title.text = "Bit Rate";
            this.chartOptions.yaxis.title.text = "bps";
            break;
          case "record_count":
            this.chartOptions.title.text = "Record Count";
            this.chartOptions.yaxis.title.text = "records per min";
            break;
        }
      }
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

  ngOnInit() {
  }

  ngOnDestroy() {
    if (!this.inputData) {
      this.unsubscribeAll();
    }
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

  @Input() streamId: string;
  @Input() telemTypes: string[];
  @Input() inputData: any[];
}
