import { Component, OnInit, Input } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { VisionUpdate } from '../vision-socket.model';
import { StreamService } from '../stream.service';
import { defaultMaxListeners } from 'events';

@Component({
  selector: 'vision-stream',
  templateUrl: './vision-stream.component.html',
  styleUrls: ['./vision-stream.component.scss']
})
export class VisionStreamComponent implements OnInit {
  public data = {};
  public chartData;
  private subscriptions = new Map<string, Subscription>();

  multi: any[];

  // options
  legend: boolean = true;
  legendPosition: string = 'right';
  showLabels: boolean = true;
  animations: boolean = true;
  xAxis: boolean = true;
  yAxis: boolean = true;
  showYAxisLabel: boolean = false;
  showXAxisLabel: boolean = false;
  showGridLines: boolean = true;
  yScaleMin: number = 0;
  autoScale: boolean = false;
  timeline: boolean = false;
  latent: boolean = false;
  colorScheme = {
    domain: ['#87cefa', '#006db0', '#676767']
  };

  public chartOptions = {
    title: {
      text: "",
      align: "left",
      style: {
        fontSize: "16px",
        color: "#666"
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
    tooltip: {
      x: {
        format: 'yyyy MMM dd HH:mm'
        /*formatter: function (value) {
          var date = new Date(value);
          var year = date.getUTCFullYear();
          var month = ("0" + (date.getUTCMonth() + 1)).slice(-2);
          var day = ("0" + (date.getUTCDay() + 1)).slice(-2);
          var hour = ("0" + (date.getUTCHours() + 1)).slice(-2);
          var min = ("0" + (date.getUTCMinutes() + 1)).slice(-2);
          var sec = ("0" + (date.getUTCSeconds() + 1)).slice(-2);
          var ms = ("00" + (date.getUTCMilliseconds() + 1)).slice(-3);

          return year + month + day + "T" + hour + min
        }*/
        /*formatter: function (value) {
          var date = new Date(value);
          var isLeapYear = function() {
            var year = date.getUTCFullYear();
            if ((year & 3) == 0) return false;
            return ((year % 100) != 0 || (year % 400) == 0);
          };
        
          // Get Day of Year
          var getDOY = function() {
            var dayCount = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
            var mn = date.getUTCMonth();
            var dn = date.getUTCDate();
            var dayOfYear = dayCount[mn] + dn;
            if (mn > 1 && isLeapYear()) dayOfYear++;
            return dayOfYear;
          };
          return getDOY();
        }*/
      }
    },    
    yaxis: {
      decimalsInFloat: 4,
      title: {
        text: "seconds"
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
        shade: "dark",
        gradientToColors: ["#d50000"],
        shadeIntensity: 1,
        type: "vertical",
        opacityFrom: 1,
        opacityTo: 1
      }
    },
    theme: {
      mode: "light"
    }
  };

  constructor(private dsn: DsnService, private stream: StreamService) {
    
  }

  private checkLatency(dataPoint: { name?: Date; value: any; }) {
    //only tlm streams have dataType
    if ( this.stream.isTelemetry(this.streamId) )
      var dataType = this.stream.getDataType(this.streamId);
    else //isTracking
      dataType = this.stream.getDataRoute(this.streamId);

    if (this.stream.isLatent(dataType, dataPoint)) {
      this.latent = true; //set as latent to apply css
    }
  }

  private updateChannel(upd: VisionUpdate) {
    for (let i = 0; i < this.chartData.length; i++) {
      /* apex */
      if (upd.data.telem_type === this.chartOptions.series[i].name) {
        let newDataPoint = {x: new Date(upd.data.msg_time), y: upd.data.data};
        this.chartOptions.series[i].data.push(newDataPoint);
      }
      /* end apex */
      if (upd.data.telem_type === this.chartData[i].name) {
        let newDataPoint = {name: new Date(upd.data.msg_time), value: upd.data.data};
        this.chartData[i].series.push(newDataPoint);
        
        if ( upd.data.telem_type === "max_latency" && !this.latent ) {
          this.checkLatency(newDataPoint);
        }
      }
    }
    this.chartData = [...this.chartData];
    this.chartOptions.series = [...this.chartOptions.series];
  }

  private loadHistory(channel: string) {
    for (let i = 0; i < this.chartData.length; i++) {
      if ( this.chartData[i].name === "bit_rate" || this.chartData[i].name === "record_count" ) {
        this.colorScheme = {
          domain: ['#FFFFFF']
        };
        this.chartOptions.colors = ['#483D8B'];
        this.chartOptions.fill.type = "solid";
        this.chartOptions.chart.type = "area";
        this.chartOptions.stroke = {
          width: 1,
          curve: "smooth"
        };
        this.chartOptions.yaxis.decimalsInFloat = 0;
        if ( this.chartData[i].name === "bit_rate" )
          this.chartOptions.yaxis.title.text = "bps"
        else
          this.chartOptions.yaxis.title.text = "records"
      }
    }

    this.chartOptions.title.text = this.chartTitle;
    
    if (this.dsn.store.get(channel)) {
      let streamData = this.dsn.store.get(channel);

      for (let i = 0; i < this.chartData.series.length; i++) {
        /* apex */
        streamData[this.chartOptions.series[i].name].forEach(datum => {
          let newDataPoint = {x: new Date(datum.msg_time), y: datum.data};
          this.chartOptions.series[i].data.push(newDataPoint);
        });
        /* end apex */

        streamData[this.chartData[i].name].forEach(datum => {
          let newDataPoint = {name: new Date(datum.msg_time), value: datum.data};
          this.chartData[i].series.push(newDataPoint);

          if ( datum.telem_type === "max_latency" && !this.latent ) {
            this.checkLatency(newDataPoint);
          }
        });
      }
      this.chartData = [...this.chartData];
      this.chartOptions.series = [...this.chartOptions.series];
    } else {
      this.dsn.getStream(channel).subscribe(streamData => {
        if (!streamData.hasOwnProperty('error')) {
          for (let i = 0; i < this.chartData.length; i++) {
            /* apex */
            streamData[this.chartOptions.series[i].name].forEach(datum => {
              let newDataPoint = {x: new Date(datum.msg_time), y: datum.data};
              this.chartOptions.series[i].data.push(newDataPoint);
            });
            /* end apex */

            streamData[this.chartData[i].name].forEach(datum => {
              let newDataPoint = {name: new Date(datum.msg_time), value: datum.data};
              this.chartData[i].series.push(newDataPoint);
              
              if ( datum.telem_type === "max_latency" && !this.latent ) {
                this.checkLatency(newDataPoint);
              }
            });
          }
          this.chartData = [...this.chartData];
          this.chartOptions.series = [...this.chartOptions.series];
        }
      });
    }
  }

  /**
   * Clear chart data
   */
  private clearChartData() {
    this.chartData = [];
    this.telemTypes.forEach((tt) => {
      this.chartData.push({ name: tt, series: [] });
      this.chartOptions.series.push({ name: tt, data: [] });
    });
    this.chartData = [...this.chartData];
  }

  private subscribeToChannels() {
    this.data = {};
    this.clearChartData();
    this.dsn.subscribeToChannel(this.streamId);
    if (!this.subscriptions.has(this.streamId)) {
      console.log('Subscribing to %s listener...', this.streamId);
      this.subscriptions.set(this.streamId, this.dsn.store$[this.streamId].subscribe((upd: VisionUpdate) => {
        this.updateChannel(upd);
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

  formatTime(time: Date) {
    let hours = time.getHours() >= 10 ? time.getHours() : '0' + time.getHours();
    let minutes = time.getMinutes() >= 10 ? time.getMinutes() : '0' + time.getMinutes();
    return hours + ':' + minutes;
  }

  ngOnInit() {
    this.subscribeToChannels();
    this.loadHistory(this.streamId);
  }

  ngOnDestroy() {
    this.unsubscribeAll();
  }

  @Input() streamId: string;
  @Input() telemTypes: string[];
  @Input() chartTitle: string;
}