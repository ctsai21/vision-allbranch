import { Injectable } from '@angular/core';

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
}