import { Component, Input, OnInit, SimpleChanges, ViewChild } from '@angular/core';
import { Subscription } from 'rxjs';
import { ChartOptions, ChartDataSets, ChartPoint } from 'chart.js';
import 'chartjs-plugin-streaming';
import 'chartjs-plugin-zoom';
import { DsnService } from '../dsn.service';
import { VisionUpdate, VisionDatum } from '../vision-socket.model';
import { BaseChartDirective, Color, Label } from 'ng2-charts';
import * as pluginAnnotations from 'chartjs-plugin-annotation';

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

  constructor(private dsn: DsnService) { }

  private formatSeriesData(data: VisionDatum[], label: string, fill: string | boolean = false) {
    let canvas = <HTMLCanvasElement>(document.getElementById('chart'));
    return {
      data: data.map(this.formatDatum),
      label: label,
      borderWidth: 1,
      pointRadius: 5,
      pointHoverRadius: 5,
      fill: fill,
      lineTension: 0,
      tension: 0,
      showLine: true
    };
  }
  

  private formatDatum(datum: VisionDatum): ChartPoint {
    return { x: datum.msg_time, y: datum.data };
  }

  private updateChart() {
    this.chart.update({
      preservation: true // prevents chartjs streaming plugin from interrupting animations during update
    });
    console.debug('chartData:', this.chartData);
  }

  private zoomTo(datum: VisionDatum) {
    if (typeof this.chart.options.scales.xAxes[0].time === 'undefined') {
      this.chart.options.scales.xAxes[0].time = {
        min: (datum.msg_time - 1).toString(),
        max: (datum.msg_time + 1).toString()
      };
    } else {
      if (parseInt(this.chart.options.scales.xAxes[0].time.min) > datum.msg_time) {
        this.chart.options.scales.xAxes[0].time.min = datum.msg_time.toString();
      }
      if (parseInt(this.chart.options.scales.xAxes[0].time.max) < datum.msg_time) {
        this.chart.options.scales.xAxes[0].time.max = datum.msg_time.toString();
      }
    }
    
  }

  private getTimeSeriesName(channel: string, telem_type: string): string {
    return channel + ' ' + telem_type
  }

  private getChartDataSeries(timeSeriesName: string) {
    let i = this.chartData.findIndex((val: ChartDataSets) => val.label === timeSeriesName);
    if (i < 0) {
      i = this.chartData.length;
      this.chartData.push({ data: [], hidden: false, label: timeSeriesName });
    }
    return this.chartData[i];
  }

  private updateChannel(channel: string, upd: VisionUpdate) {
    const timeSeriesName = this.getTimeSeriesName(channel, upd.data.telem_type);
    const chartDataSeries = this.getChartDataSeries(timeSeriesName);
    console.log('Updating %s series...', timeSeriesName, chartDataSeries);
    if (typeof upd === 'undefined') {
      console.debug('Update is undefined.')
    } else {
      chartDataSeries.data.push(<number & ChartPoint>this.formatDatum(upd.data));
      chartDataSeries.data.sort((a, b) => a.x - b.x); // all ChartPoints must be (x, y)
      this.zoomTo(upd.data);
      this.updateChart();
    }
  }

  private loadHistory(channel) {
    if (!this.chartData[0].label) {
      // remove the placeholder dataset
      this.chartData.shift();
    }
    this.data[channel] = this.dsn.store.get(channel);
    if (typeof (this.data[channel]) === 'undefined') {
      console.debug('No historical data for %s', channel, this.dsn.store);
      this.data[channel] = [];
      for (let tt in TelemType) {
        let timeSeriesName = this.getTimeSeriesName(channel, tt);
        this.chartData.push(this.formatSeriesData([], timeSeriesName));
      }
    } else {
      console.debug('Found historical data for %s', channel, this.data[channel]);
      this.data[channel].forEach(datum => {
        const timeSeriesName = this.getTimeSeriesName(channel, datum.telem_type);
        const chartDataSeries = this.getChartDataSeries(timeSeriesName);
        chartDataSeries.data.push(<number & ChartPoint>this.formatDatum(datum));
      });
    }
    this.updateChart();
  }

  private subscribeToChannels() {
    const SUBCHANNELS = ['rt', 'telem'];
    this.data = {};
    this.chartData = [{ data: [] }];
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

  unsubscribeAll() {
    this.subscriptions.forEach((sub, channel) => {
      console.log('Unsubscribing from %s listener...', channel);
      sub.unsubscribe();
    });
    this.subscriptions.clear();
  }

  ngOnInit() {
    let canvas = <HTMLCanvasElement>(document.getElementById('chart'));
    let ctx = canvas.getContext("2d");
    let gradientFill = ctx.createLinearGradient(0, 0, 0, 500);
    gradientFill.addColorStop(0.0, "rgba(80, 120, 255, 0.15)");
    gradientFill.addColorStop(1.0, "rgba(255, 120, 100, 0.15)");
    let gradientFill2 = ctx.createLinearGradient(0, 0, 0, 500);
    gradientFill2.addColorStop(0.0, "rgba(50, 255, 200, 0.2)");
    gradientFill2.addColorStop(1.0, "rgba(50, 255, 200, 0.05)");
    // Temporarily disable gradient fills
    // this.lineChartColors.forEach((theme, i) => {
    //   if (i === 0) {
    //     (<any>theme).backgroundColor = gradientFill;
    //     (<any>theme).fillColor = gradientFill;
    //   } else {
    //     (<any>theme).backgroundColor = gradientFill2;
    //     (<any>theme).fillColor = gradientFill2;
    //   }
    // });
    this.subscribeToChannels();
  }

  /**
   * Clear chart data
   */
  clearChartData() {
    this.chartData = [{ data: [], hidden: true }];
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes.streamId.currentValue !== changes.streamId.previousValue) {
      this.clearChartData();
      if (!this.subscriptions.has(this.streamId)) {
        this.subscribeToChannels();
      }
    }
  }

  ngOnDestroy() {
    this.unsubscribeAll();
  }

  @Input() streamId: string;

  @ViewChild(BaseChartDirective, { static: true }) chart: BaseChartDirective;
  public data = {};
  public spacecraft = {};
  public scid: string;
  private subscriptions = new Map<string, Subscription>();
  public sid: string;
  public chartData: ChartDataSets[] = [{ data: [], hidden: true }];
  public chartType = 'line'
  public chartLegend = true
  public chartPlugins = [pluginAnnotations];
  public chartOptions: ChartOptions | any = {
    responsive: true,
    scales: {
      xAxes: [{
        gridLines: {
          color: 'rgba(50,255,200, 0.3)',
          borderDash: [2, 8]
        },
        ticks: {
          autoSkipPadding: 30
        },
        type: 'realtime',
        realtime: {
          duration: 1000 * 60 * 30, // 30 minute window
          frameRate: 0.2,
          ttl: 3600000
        }
      }],
      yAxes: [
        {
          id: 'y-axis-0',
          position: 'left',
        },
        {
          id: 'y-axis-1',
          position: 'right',
          gridLines: {
            color: 'rgba(50,255,200, 0.3)',
            borderDash: [2, 8]
          },
          ticks: {
            fontColor: 'rgba(50,255,200, 1.0)',
          }
        }
      ]
    },
    pan: {
      enabled: true,    // Enable panning
      mode: 'x',        // Allow panning in the x direction
      rangeMin: {
        x: null       // Min value of the delay option
      },
      rangeMax: {
        x: null       // Max value of the delay option
      }
    },
    zoom: {
      enabled: true,    // Enable zooming
      mode: 'x',        // Allow zooming in the x direction
      rangeMin: {
        x: null       // Min value of the duration option
      },
      rangeMax: {
        x: null       // Max value of the duration option
      }
    },
    annotation: {
      // annotations: [
      //   {
      //     type: 'line',
      //     mode: 'vertical',
      //     scaleID: 'x-axis-0',
      //     value: 'March',
      //     borderColor: 'orange',
      //     borderWidth: 2,
      //     label: {
      //       enabled: true,
      //       fontColor: 'orange',
      //       content: 'LineAnno'
      //     }
      //   },
      // ],
    },
  };
  public lineChartColors: Color[] = [
    { // grey
      backgroundColor: 'rgba(148,159,177, 1)',
      borderColor: 'rgba(148,159,177, 1)',
      pointBackgroundColor: 'rgba(148,159,177,1)',
      pointBorderColor: '#fff',
      pointHoverBackgroundColor: '#fff',
      pointHoverBorderColor: 'rgba(148,159,177,0.8)'
    },
    { // cyan
      backgroundColor: 'rgba(77,83,96,0.75)',
      borderColor: 'rgba(50,255,200, 0.75)',
      pointBackgroundColor: 'rgba(50,255,200, 0.75)',
      pointBorderColor: 'rgba(50,255,200, 0.75)',
      pointHoverBackgroundColor: '#fff',
      pointHoverBorderColor: 'rgba(77,83,96,1)'
    },
    { // red
      backgroundColor: 'rgba(255,75,50, 0.75)',
      borderColor: 'rgba(255,150,75, 0.75)',
      pointBackgroundColor: 'rgba(255,75,50, 0.75)',
      pointBorderColor: 'rgba(255,150,50, 0.75)',
      pointHoverBackgroundColor: '#f00',
      pointHoverBorderColor: 'rgba(255,255,255, 1)'
    },
    { // green
      backgroundColor: 'rgba(75,255,50, 0.75)',
      borderColor: 'rgba(200,255,150, 0.75)',
      pointBackgroundColor: 'rgba(75,255,50, 0.75)',
      pointBorderColor: 'rgba(200,255,150, 0.75)',
      pointHoverBackgroundColor: '#0f0',
      pointHoverBorderColor: 'rgba(255,255,255, 1)'
    },
    { // purple
      backgroundColor: 'rgba(200,50,255, 0.75)',
      borderColor: 'rgba(200,75,255, 0.75)',
      pointBackgroundColor: 'rgba(200,50,255, 0.75)',
      pointBorderColor: 'rgba(200,75,255, 0.75)',
      pointHoverBackgroundColor: '#c0f',
      pointHoverBorderColor: 'rgba(255,255,255, 1)'
    }
  ];

}
