import { Injectable } from '@angular/core';

import { INominalRange } from './nominal-range.model';
import { AppConfig } from './app.config';

@Injectable({
    providedIn: 'root'
})
export class StreamService {
    constructor() {}

    public getDataType(streamId: string) {
        const idArray = streamId.split('.');
        return idArray[1];
    }

    public isNominal(dataPoint: { name: string, value: number }, dataType: string) {
        let nominalRange: INominalRange | undefined = AppConfig.settings.data.nominalRange[dataType];
        if (nominalRange === undefined) {
            // @TODO: we need to consider what should happen if the config isn't found and it's also not meant to be record_count
            nominalRange = AppConfig.settings.data.nominalRange['record_count'];
        }
        console.log(dataPoint);
        return (nominalRange.max && dataPoint.value > nominalRange.max) || (nominalRange.min && dataPoint.value < nominalRange.min);
    }
}