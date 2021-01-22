import { Component, OnInit, Input, SimpleChanges } from '@angular/core';
import { Subscription } from 'rxjs';
import { DsnService } from '../dsn.service';
import { VisionUpdate } from '../vision-socket.model';
import { AppConfig } from '../app.config';
import { INominalRange } from '../nominal-range.model';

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

  constructor(private dsn: DsnService, private appConfig: AppConfig) {}

  private getDataType() {
    const idArray = this.streamId.split('.');
    return idArray[1];
  }

  private isNominal(dataPoint) {
    let dataType = this.getDataType();
    let nominalRange: INominalRange | undefined = AppConfig.settings.data.nominalRange[dataType];
    if (nominalRange === undefined) {
      // @TODO: we need to consider what should happen if the config isn't found and it's also not meant to be record_count
      nominalRange = AppConfig.settings.data.nominalRange['record_count'];
    }
    console.log(dataPoint);
    return (nominalRange.max && dataPoint.value > nominalRange.max) || (nominalRange.min && dataPoint.value < nominalRange.min);
  }

  private checkLatency(dataPoint) {
    let dataType = this.getDataType();
    let nominalRange: INominalRange | undefined = AppConfig.settings.data.nominalRange[dataType];
    if (nominalRange === undefined) {
      nominalRange = AppConfig.settings.data.nominalRange['record_count'];
    }

    if (!this.isNominal(dataPoint)) {
        console.debug('%s value %.2d is outside of nominal range:', dataType, dataPoint.value, nominalRange);
        this.latent = true; //set as latent to apply css
        //change the line color
        /*this.colorScheme = {
          domain: ['#ce0018']
        };*/
    }
  }

  private updateChannel(upd: VisionUpdate) {
    for (let i = 0; i < this.chartData.length; i++) {
      if (upd.data.telem_type === this.chartData[i].name) {
        let newDataPoint = {name: new Date(upd.data.msg_time), value: upd.data.data};
        this.chartData[i].series.push(newDataPoint);
        
        if ( upd.data.telem_type === "max_latency" && !this.latent ) {
          this.checkLatency(newDataPoint);
        }
      }
    }
    this.chartData = [...this.chartData];
  }

  private loadHistory(channel: string) {
    for (let i = 0; i < this.chartData.length; i++) {
      if ( this.chartData[i].name === "bit_rate" || this.chartData[i].name === "record_count" ) {
        this.colorScheme = {
          domain: ['#FFFFFF']
        };
      }
    }

    if (this.dsn.store.get(channel)) {
      let streamData = this.dsn.store.get(channel);
      for (let i = 0; i < this.chartData.length; i++) {
        streamData[this.chartData[i].name].forEach(datum => {
          let newDataPoint = {name: new Date(datum.msg_time), value: datum.data};
          this.chartData[i].series.push(newDataPoint);

          if ( datum.telem_type === "max_latency" && !this.latent ) {
            this.checkLatency(newDataPoint);
          }
        });
      }
      this.chartData = [...this.chartData];
    } else {
      this.dsn.getStream(channel).subscribe(streamData => {
        if (!streamData.hasOwnProperty('error')) {
          for (let i = 0; i < this.chartData.length; i++) {
            streamData[this.chartData[i].name].forEach(datum => {
              let newDataPoint = {name: new Date(datum.msg_time), value: datum.data};
              this.chartData[i].series.push(newDataPoint);
              
              if ( datum.telem_type === "record_count" && !this.latent ) { //rm: don't have to wait for next minute's data
              //if ( datum.telem_type === "max_latency" && !this.latent ) {
                this.checkLatency(newDataPoint);
              }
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