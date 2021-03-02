import { Component, OnInit, Input } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { VisionUpdate } from '../vision-socket.model';
import { StreamService } from '../stream.service';

@Component({
  selector: 'vision-stream',
  templateUrl: './vision-stream.component.html',
  styleUrls: ['./vision-stream.component.scss']
})
export class VisionStreamComponent implements OnInit {
  private subscriptions = new Map<string, Subscription>();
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
      decimalsInFloat: 4,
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
  private updateChannel(datum) {
    let newDataPoint = {x: new Date(datum.msg_time), y: datum.data};
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if (datum.telem_type === this.chartOptions.series[i].name) {
        this.chartOptions.series[i].data.push(newDataPoint);
        this.chartOptions.series = [...this.chartOptions.series];
        if (datum.telem_type != "bit_rate" && datum.telem_type != "record_count")
          this.setGradients(newDataPoint.y);
      }
    }
  }

  private setGradients(value: number) {
    let route = this.stream.getDataRoute(this.streamId);
    if ( (route === "hsf"       && value >= 2)
      || (route === "hrll"      && value >= 2)
      || (route === "expedited" && value >= 8)
      || (route === "cfdp"      && value >= 180)
      || (route === "complete"  && value >= 600)
      || (route === "offline"   && value >= 86400) ) {
        this.chartOptions.fill = {
          type: "gradient",
          gradient: {
            type: "vertical",
            colorStops: 
            [
              [
                {
                  offset: 0,
                  color: "#d50000",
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
        }
    }
    else {
      if ( (route === "hsf"       && value >= 1)
        || (route === "hrll"      && value >= 1)
        || (route === "expedited" && value >= 6)
        || (route === "cfdp"      && value >= 120)
        || (route === "complete"  && value >= 480)
        || (route === "offline"   && value >= 57600) ) {
          this.chartOptions.fill = {
            type: "gradient",
            gradient: {
              type: "vertical",
              colorStops: 
              [
                [
                  {
                    offset: 0,
                    color: "#FFF000",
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
          }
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
      streamData[this.chartOptions.series[i].name].forEach(datum => {
        this.updateChannel(datum)
      });
    }
  }

  /* Changes the chart options for the single series charts */
  private initCharts() {
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if ( this.chartOptions.series[i].name === "bit_rate" || this.chartOptions.series[i].name === "record_count" ) {
        // we want this to look a lot different than the latency graphs
        this.chartOptions.colors = ['#483D8B'];
        this.chartOptions.fill.type = "solid";
        this.chartOptions.fill.gradient.colorStops = [];
        this.chartOptions.chart.type = "area";
        this.chartOptions.stroke = {
          width: 1,
          curve: "smooth"
        };
        this.chartOptions.yaxis.decimalsInFloat = 0;
        switch (this.chartOptions.series[i].name) {
          case "bit_rate":
            this.chartOptions.title.text = "Bit Rate";
            this.chartOptions.yaxis.title.text = "bps";
            break;
          case "record_count":
            this.chartOptions.title.text = "Record Count";
            this.chartOptions.yaxis.title.text = "records";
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
    this.clearChartData();
    this.dsn.subscribeToChannel(this.streamId);
    if (!this.subscriptions.has(this.streamId)) {
      console.log('Subscribing to %s listener...', this.streamId);
      this.subscriptions.set(this.streamId, this.dsn.store$[this.streamId].subscribe((upd: VisionUpdate) => {
        this.updateChannel(upd.data);
      }));
    }
  }

  private unsubscribeAll() {
    this.subscriptions.forEach((sub, channel) => {
      console.log('Unsubscribing from %s listener...', channel);
      sub.unsubscribe();
    });
    this.subscriptions.clear();
  }

  ngOnInit() {
    this.subscribeToChannels();
    this.initCharts();
    this.getHistory(this.streamId);
  }

  ngOnDestroy() {
    this.unsubscribeAll();
  }

  @Input() streamId: string;
  @Input() telemTypes: string[];
  @Input() chartTitle: string;
}