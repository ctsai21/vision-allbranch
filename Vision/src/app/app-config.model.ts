import { INominalRange } from './nominal-range.model';

export interface IAppConfig {
    data: {
        nominalRange: {
            hrll: INominalRange,
            hsf: INominalRange,
            expedited: INominalRange,
            cfdp: INominalRange,
            record_count: INominalRange,
            complete: INominalRange,
            offline: INominalRange
        }
    }
}