import { Component, OnInit, Input, SimpleChanges } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { VisionUpdate } from '../vision-socket.model';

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

  constructor(private dsn: DsnService) {}

  private updateChannel(upd: VisionUpdate) {
    for (let i = 0; i < this.chartData.length; i++) {
      if (upd.data.telem_type === this.chartData[i].name) {
        this.chartData[i].series.push({name: new Date(upd.data.msg_time), value: upd.data.data});
      }
    }
    this.chartData = [...this.chartData];
  }

  private loadHistory(channel: string) {
    if (this.dsn.store.get(channel)) {
      let streamData = this.dsn.store.get(channel);
      for (let i = 0; i < this.chartData.length; i++) {
        streamData[this.chartData[i].name].forEach(datum => {
          this.chartData[i].series.push({name: new Date(datum.msg_time), value: datum.data});
        });
      }
      this.chartData = [...this.chartData];
    } else {
      this.dsn.getStream(channel).subscribe(streamData => {
        if (!streamData.hasOwnProperty('error')) {
          for (let i = 0; i < this.chartData.length; i++) {
            streamData[this.chartData[i].name].forEach(datum => {
              this.chartData[i].series.push({name: new Date(datum.msg_time), value: datum.data});
            });
          }
          this.chartData = [...this.chartData];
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
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes.streamId.currentValue !== changes.streamId.previousValue) {
      this.clearChartData();
      console.log('Loading history for %s...', this.streamId);
      this.loadHistory(this.streamId);
      if (!this.subscriptions.has(this.streamId)) {
        this.subscribeToChannels();
      }
    }
  }

  ngOnDestroy() {
    this.unsubscribeAll();
  }

  @Input() streamId: string;
  @Input() telemTypes: string[];
}