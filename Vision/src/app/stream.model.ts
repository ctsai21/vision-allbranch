import { VisionDatum } from './vision-socket.model';

export class Stream {
  stream_id: string;
  stream_type: string;
  msg_type: string;
  cap_or_dlv: string;
  data_route: string;
  sc_id: string;
  msg_src: string;
  dss_id: string;
  session_id: string;
  start_time: string;
  equip_id?: string;
  vs_id?: string;
  vc_id?: string;
  pc_id?: string;
  dl_band?: string;
  data_type?: string;
  trk_type?: string;
  trk_subtype?: string;
  trk_chan_num?: string;
  priority?: number;
  data?: {
      min_latency: VisionDatum[],
      avg_latency: VisionDatum[],
      max_latency: VisionDatum[],
      bit_rate: VisionDatum[],
      record_count: VisionDatum[],
  };
}
