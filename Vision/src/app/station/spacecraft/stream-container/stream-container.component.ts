import { Component, Input, OnInit, SimpleChanges } from '@angular/core';

@Component({
  selector: 'stream-container',
  templateUrl: './stream-container.component.html',
  styleUrls: ['./stream-container.component.scss']
})
export class StreamContainerComponent implements OnInit {
  public isExpanded: boolean = false;
  public streamData = {
    latencies: null,
    bit_rate: null,
    record_count: null,
  };

  getSeriesType(series: string) {
    if ( series.toLowerCase().includes('dlvseries') )
      return 'DELIVERY';
    else if ( series.toLowerCase().includes('capseries') )
      return 'CAPTURE';
    else
      return 'unknown';
  }

  parseStreamIdTitle(streamId: string) {
    const idArray = streamId.split('.');
    let parsedId = [];
    let streamType = idArray[0]
    if (streamType === 'tlm') {
      parsedId = [
        idArray[10].toUpperCase()
        + ' TELEMETRY '
        + this.getSeriesType(idArray[12])
      ]
    } else {
      parsedId = [
        idArray[7].toUpperCase()
        + ' TRACKING '
        + this.getSeriesType(idArray[9])
      ]
    }
    return parsedId
  }

  parseStreamIdStream(streamId: string) {
    const idArray = streamId.split('.');
    let parsedId = [];
    let streamType = idArray[0]
    if (streamType === 'tlm') {
      parsedId = [
        'SC ' + idArray[1],
        'DSS ' + idArray[3],
        'CHAN: ' + idArray[4],
        'VS ' + idArray[5],
        'VC ' + idArray[6],
        'PC ' + idArray[7],
        idArray[8].toUpperCase() + ' BAND'
      ]
    } else {
      parsedId = [
        'SC ' + idArray[1],
        'DSS ' + idArray[3],
        'Type ' + idArray[4],
        'Subtype ' + idArray[5].toUpperCase(),
        'Channel ' + idArray[6]
      ]
    }
    return parsedId.join(' | ')
  }

  toggleStream() {
    this.isExpanded = !this.isExpanded;
  }

  ngOnInit() {
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes.streamId.currentValue !== changes.streamId.previousValue) {
      this.isExpanded = false;
      if (this.inputData) {
        this.streamData.latencies = [this.inputData.max_latency, this.inputData.avg_latency, this.inputData.min_latency];
        this.streamData.bit_rate = [this.inputData.bit_rate];
        this.streamData.record_count = [this.inputData.record_count];
      }
    }
  }

  @Input() streamId: string;
  @Input() inputData;
}
