import { ILatencyThresholds } from './latency-thresholds.model';

export interface IAnnouncement {
    icon: string,
    text: string
}

export interface IAppConfig {
    announcement: IAnnouncement,
    data: {
        latencyThresholds: {
            hsf: ILatencyThresholds,
            hrll: ILatencyThresholds,
            expedited: ILatencyThresholds,
            cfdp: ILatencyThresholds,
            complete: ILatencyThresholds,
            offline: ILatencyThresholds
        }
    }
}