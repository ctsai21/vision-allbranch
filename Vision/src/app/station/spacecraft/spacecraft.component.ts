import { Component, OnInit, OnDestroy, ViewChild } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import { ChartOptions, ChartDataSets, ChartPoint } from 'chart.js';
import 'chartjs-plugin-streaming';
import 'chartjs-plugin-zoom';
import { BaseChartDirective, Color, Label } from 'ng2-charts';
import * as pluginAnnotations from 'chartjs-plugin-annotation';
import { DsnService } from '../../dsn.service';
import { VisionUpdate } from '../../vision-socket.model';

export interface SpacecraftRoute {
  sid: string,
  scid: string
}

@Component({
  selector: 'app-spacecraft',
  templateUrl: './spacecraft.component.html',
  styleUrls: ['./spacecraft.component.scss'],
  host: { 'class': 'main-content' }
})
export class SpacecraftComponent implements OnInit, OnDestroy {
  constructor(private dsn: DsnService, private route: ActivatedRoute) {}

  private formatSeriesData(data:number[][], label:string, fill:string|boolean = false) {
    let canvas = <HTMLCanvasElement>(document.getElementById('chart'));
    var ctx = canvas.getContext("2d");
    var gradientFill = ctx.createLinearGradient(500, 0, 100, 0);
    gradientFill.addColorStop(0, "rgba(128, 182, 244, 0.8)");
    gradientFill.addColorStop(1, "rgba(244, 144, 128, 0.8)");
    return {
      data: data.map(this.formatDatum),
      label: label,
      borderColor: 'white',
      borderWidth: 1,
      pointBackgroundColor: ['#000', '#00bcd6', '#d300d6'],
      pointBorderColor: ['#000', '#00bcd6', '#d300d6'],
      pointRadius: 5,
      pointHoverRadius: 5,
      fill: fill,
      fillColor: [gradientFill, gradientFill, gradientFill],
      tension: 0.4,
      showLine: true
    };
  }

  private formatDatum(datum: number[]): ChartPoint {
    return {x: Math.round(datum[0]*1000), y: datum[1]};
  }

  private updateChart() {
    this.chart.update({
      preservation: true
    });
    console.log('chartData.data:', this.chartData.map(cd=>cd.data));
  }

  private updateChannel(channel:string, upd: VisionUpdate) {
    console.log('Updating %s series...', channel);
    const i = this.chartData.findIndex((val: ChartDataSets)=>val.label === channel);
    this.chartData[i].data.push(<number & ChartPoint>this.formatDatum(upd.data));
    this.updateChart();
  }

  private loadHistory(channel) {
    if (!this.chartData[0].label) {
      // remove the placeholder dataset
      this.chartData.shift();
    }
    this.data[channel] = this.dsn.store.get(channel);
    if (typeof (this.data[channel]) === 'undefined') {
      this.data[channel] = [];
    }
    this.chartData.push(<ChartDataSets>this.formatSeriesData(this.data[channel], channel, 'origin'));
    this.updateChart();
  }

  private subscribeToChannels() {
    const SUBCHANNELS = ['rt', 'telem'];
    this.data = {};
    this.chartData = [{data: []}];
    SUBCHANNELS.forEach((subchan) => {
      const channel = this.scid + '.' + subchan;
      if (this.oldScid) {
        const oldChan = this.oldScid + '.' + subchan;
        // don't unsubscribe to channels
        // this.dsn.unsubscribeFromChannel(oldChan);
      }
      
      this.dsn.subscribeToChannel(channel);
      this.loadHistory(channel);
      if (!this.subscriptions.has(channel)) {
        console.log('Subscribing to %s listener...', channel);
        this.subscriptions.set(channel, this.dsn.store$[channel].subscribe((upd: VisionUpdate) => {
          this.updateChannel(channel, upd);
        }));
      }
    });
  }

  unsubscribeAll() {
    this.subscriptions.forEach((sub, channel)=>{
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
    this.lineChartColors.forEach((theme, i)=>{
      if (i === 0) {
        (<any>theme).backgroundColor = gradientFill;
        (<any>theme).fillColor = gradientFill;
      } else {
        (<any>theme).backgroundColor = gradientFill2;
        (<any>theme).fillColor = gradientFill2;
      }
    });
    this.route.paramMap.subscribe(params => {
      this.oldScid = this.scid;
      this.unsubscribeAll();
      this.sid = params.get('sid');
      this.scid = params.get('scid');
      this.subscribeToChannels();
      this.dsn.getSpacecraft(this.scid).subscribe((data:{})=>{
        this.spacecraft = data;
        console.log('spacecraft %s:', this.scid, data);
      });
    });
  }

  ngOnDestroy() {
    this.unsubscribeAll();
  }

  @ViewChild(BaseChartDirective, { static: true }) chart: BaseChartDirective;
  public data = {};
  public spacecraft = {};
  public scid: string;
  private subscriptions = new Map<string, Subscription>();
  public sid: string;
  private oldScid: string;
  public chartData: ChartDataSets[] = [{data: [], hidden: true}];
  public chartType = 'scatter'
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
          duration: 120000,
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
            borderDash: [2,8]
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
      backgroundColor: 'rgba(148,159,177,0.2)',
      borderColor: 'rgba(148,159,177,1)',
      pointBackgroundColor: 'rgba(148,159,177,1)',
      pointBorderColor: '#fff',
      pointHoverBackgroundColor: '#fff',
      pointHoverBorderColor: 'rgba(148,159,177,0.8)'
    },
    { // dark grey
      backgroundColor: 'rgba(77,83,96,0.2)',
      borderColor: 'rgba(50,255,200, 0.5)',
      pointBackgroundColor: 'rgba(50,255,200, 0.5)',
      pointBorderColor: 'rgba(50,255,200, 1.0)',
      pointHoverBackgroundColor: '#fff',
      pointHoverBorderColor: 'rgba(77,83,96,1)'
    },
    { // cyan
      backgroundColor: 'rgba(50,255,200, 0.3)',
      borderColor: 'rgba(50,255,200, 1.0)',
      pointBackgroundColor: 'rgba(148,159,177,1)',
      pointBorderColor: 'rgba(50,255,200, 1.0)',
      pointHoverBackgroundColor: '#fff',
      pointHoverBorderColor: 'rgba(148,159,177,0.8)'
    }
  ];
}
