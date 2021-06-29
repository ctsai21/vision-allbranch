import { Component, Input, OnInit, SimpleChanges } from '@angular/core';
import { Stream } from '../../../stream.model';

@Component({
  selector: 'stream-container',
  templateUrl: './stream-container.component.html',
  styleUrls: ['./stream-container.component.scss']
})
export class StreamContainerComponent implements OnInit {
  public isFirst: boolean = false;
  public isExpanded: boolean = false;
  public streamData = {
    latencies: null,
    bit_rate: null,
    record_count: null,
  };

  parseStreamTitle() {
    const title = [
      this.streamInfo.data_route.toUpperCase(),
      this.streamInfo.stream_type.toUpperCase(),
      this.streamInfo.cap_or_dlv.toUpperCase(),
    ];
    return title.join(' ');
  }

  parseStreamInfo() {
    let info = [];
    const streamType = this.streamInfo.stream_type;
    if (this.showMoreInfo) {
      info = ['ST ' + this.streamInfo.msg_src.split('@')[1].toUpperCase()]
    }
    if (streamType === 'telemetry') {
      info = [
        ...info,
        'SC ' + this.streamInfo.sc_id,
        'DSS ' + this.streamInfo.dss_id,
        'Channel ' + this.streamInfo.equip_id,
        'VS ' + this.streamInfo.vs_id,
        'VC ' + this.streamInfo.vc_id,
        'PC ' + this.streamInfo.pc_id,
        this.streamInfo.dl_band.toUpperCase() + ' Band',
        'Session ' + this.streamInfo.session_id,
      ]
    } else {
      info = [
        ...info,
        'SC ' + this.streamInfo.sc_id,
        'DSS ' + this.streamInfo.dss_id,
        'Type ' + this.streamInfo.trk_type,
        'Subtype ' + this.streamInfo.trk_subtype,
        'Channel ' + this.streamInfo.trk_chan_num,
        'Session ' + this.streamInfo.session_id,
      ]
    }
    if (this.showMoreInfo) {
      info = [ ...info, 'Data Start Time ' + this.streamInfo.start_time.replace('T', ' ') ]
    }
    return info.join(' | ')
  }

  toggleStream() {
    this.isExpanded = !this.isExpanded;
  }

  ngOnInit() {
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes.expand) {
      this.isExpanded = changes.expand.currentValue;
    } else if (changes.streamId.currentValue !== changes.streamId.previousValue) {
      this.isExpanded = false;
    }
    if (this.streamInfo.data) {
      this.streamData.latencies = [this.streamInfo.data.max_latency, this.streamInfo.data.avg_latency, this.streamInfo.data.min_latency];
      this.streamData.bit_rate = [this.streamInfo.data.bit_rate];
      this.streamData.record_count = [this.streamInfo.data.record_count];
    }
  }

  @Input() streamId: string;
  @Input() streamInfo: Stream;
  @Input() showMoreInfo: boolean;
  @Input() expand: boolean;
}
