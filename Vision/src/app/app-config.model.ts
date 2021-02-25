import { ILatencyThresholds } from './latency-thresholds.model';

export interface IAppConfig {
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