import { Injectable } from '@angular/core';
import { ILatencyThresholds } from './latency-thresholds.model';
import { AppConfig } from './app.config';

@Injectable({
    providedIn: 'root'
})
export class StreamService {
    constructor() {}

    public isTelemetry(streamId: string) {
        const idArray = streamId.split('.');
        return idArray[0] === 'tlm';
    }

    public getDataRoute(streamId: string) {
        const idArray = streamId.split('.');
        return idArray[0] === 'trk' ? idArray[7] : idArray[10];
    }

    public isLatent(dataRoute: string, value: number) {
        let latencyThresholds: ILatencyThresholds = AppConfig.settings.data.latencyThresholds[dataRoute];
        return (latencyThresholds.latent && (value > latencyThresholds.latent));
    }

    public isNearLatent(dataRoute: string, value: number) {
        let latencyThresholds: ILatencyThresholds = AppConfig.settings.data.latencyThresholds[dataRoute];
        return (latencyThresholds.warn && (value > latencyThresholds.warn));
    }
}