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
  public data = {};
  private subscriptions = new Map<string, Subscription>();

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

  private updateChannel(upd: VisionUpdate) {
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if (upd.data.telem_type === this.chartOptions.series[i].name) {
        let newDataPoint = {x: new Date(upd.data.msg_time), y: upd.data.data};
        this.chartOptions.series[i].data.push(newDataPoint);
      }
    }
    this.chartOptions.series = [...this.chartOptions.series];
  }

  private loadHistory(channel: string) {
    for (let i = 0; i < this.chartOptions.series.length; i++) {
      if ( this.chartOptions.series[i].name === "bit_rate" || this.chartOptions.series[i].name === "record_count" ) {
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
        if ( this.chartOptions.series[i].name === "bit_rate" )
          this.chartOptions.yaxis.title.text = "bps"
        else
          this.chartOptions.yaxis.title.text = "records"
      }
    }

    this.chartOptions.title.text = this.chartTitle;
    
    if (this.dsn.store.get(channel)) {
      let streamData = this.dsn.store.get(channel);

      for (let i = 0; i < this.chartOptions.series.length; i++) {
        streamData[this.chartOptions.series[i].name].forEach(datum => {
          let newDataPoint = {x: new Date(datum.msg_time), y: datum.data};
          this.chartOptions.series[i].data.push(newDataPoint);
        });
      }
      this.chartOptions.series = [...this.chartOptions.series];
    } else {
      this.dsn.getStream(channel).subscribe(streamData => {
        if (!streamData.hasOwnProperty('error')) {
          for (let i = 0; i < this.chartOptions.series.length; i++) {
            streamData[this.chartOptions.series[i].name].forEach(datum => {
              let newDataPoint = {x: new Date(datum.msg_time), y: datum.data};
              this.chartOptions.series[i].data.push(newDataPoint);
            });
          }
          this.chartOptions.series = [...this.chartOptions.series];
        }
      });
    }
  }

  /**
   * Clear chart data
   */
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