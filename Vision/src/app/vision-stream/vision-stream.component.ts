import { Component, OnInit, Input, SimpleChanges } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { VisionUpdate } from '../vision-socket.model';

enum TelemType {
  min_latency = 'min_latency',
  avg_latency = 'avg_latency',
  max_latency = 'max_latency',
  bit_rate = 'bit_rate',
  record_count = 'record_count'
}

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
  timeline: boolean = false;

  colorScheme = {
    domain: ['#5AA454', '#E44D25', '#CFC0BB', '#7aa3e5', '#a8385d', '#aae3f5']
  };

  constructor(private dsn: DsnService) {}

  private updateChannel(channel: string, upd: VisionUpdate) {
    for (let i = 0; i < this.chartData.length; i++) {
      if (upd.data.telem_type === this.chartData[i].name) {
        this.chartData[i].series.push({name: new Date(upd.data.msg_time), value: upd.data.data});
      }
    }
    this.chartData = [...this.chartData];
  }

  private loadHistory(channel) {
    this.data[channel] = this.dsn.store.get(channel);
    if (typeof(this.data[channel]) !== 'undefined') {
      console.log(`historical data for ${channel}`, this.data[channel]);
      this.data[channel].forEach(datum => {
        for (let i = 0; i < this.chartData.length; i++) {
          if (datum.data.telem_type === this.chartData[i].name) {
            this.chartData[i].series.push({name: new Date(datum.data.msg_time), value: datum.data.data});
          }
        }
      });
      this.chartData = [...this.chartData];
    }
  }

  private subscribeToChannels() {
    this.data = {};
    this.clearChartData();
    this.dsn.subscribeToChannel(this.streamId);
    console.log('Loading history for %s...', this.streamId);
    this.loadHistory(this.streamId);
    if (!this.subscriptions.has(this.streamId)) {
      console.log('Subscribing to %s listener...', this.streamId);
      this.subscriptions.set(this.streamId, this.dsn.store$[this.streamId].subscribe((upd: VisionUpdate) => {
        this.updateChannel(this.streamId, upd);
      }));
    }
  }

  ngOnInit() {
    this.subscribeToChannels();
  }

  /**
   * Clear chart data
   */
  clearChartData() {
    this.chartData = [
      {
        name: 'min_latency',
        series: []
      },
      {
        name: 'avg_latency',
        series: []
      },
      {
        name: 'max_latency',
        series: []
      },
      {
        name: 'bit_rate',
        series: []
      },
      {
        name: 'record_count',
        series: []
      }
    ];
    this.chartData = [...this.chartData];
  }

  // ngOnChanges(changes: SimpleChanges) {
  //   if (changes.streamId.currentValue !== changes.streamId.previousValue) {
  //     this.clearChartData();
  //     if (!this.subscriptions.has(this.streamId)) {
  //       this.subscribeToChannels();
  //     }
  //   }
  // }

  @Input() streamId: string;
}