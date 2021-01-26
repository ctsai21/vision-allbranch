import { ILatencyThresholds } from './latency-thresholds.model';

export interface IAppConfig {
    data: {
        latencyThresholds: {
            hrll: ILatencyThresholds,
            hsf: ILatencyThresholds,
            expedited: ILatencyThresholds,
            cfdp: ILatencyThresholds,
            complete: ILatencyThresholds,
            offline: ILatencyThresholds
        }
    }
}