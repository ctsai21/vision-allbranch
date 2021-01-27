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

    public getDataType(streamId: string) {
        const idArray = streamId.split('.');
        return idArray[10];
    }

    public getDataRoute(streamId: string) {
        const idArray = streamId.split('.');
        return idArray[0] === 'trk' ? idArray[7] : idArray[10];
    }

    public isLatent(dataType: string, dataPoint: { value: number; }) {
        let latencyThresholds: ILatencyThresholds | undefined = AppConfig.settings.data.latencyThresholds[dataType];
        //TODO: handle undefined?
        console.log(dataPoint);
        return (latencyThresholds.latent && (dataPoint.value > latencyThresholds.latent));
    }
}