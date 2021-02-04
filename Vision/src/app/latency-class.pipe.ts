import { Pipe, PipeTransform } from '@angular/core';
import { ILatencyThresholds } from './latency-thresholds.model';
import { AppConfig } from './app.config';

// CSS class names
var INACTIVE = 'inactive';
var NOMINAL  = 'nominal';
var WARN     = 'warn';
var LATENT   = 'latent';

// Values above this % will be tagged as warning
var LIMIT_RATIO = 0.9;


@Pipe({
  name: 'latencyClass'
})
export class LatencyClassPipe implements PipeTransform {

  transform(value: number, path: string): string {
    if (value == 0) return INACTIVE;

    let latencyThresholds: ILatencyThresholds | undefined = AppConfig.settings.data.latencyThresholds[path];
    if (latencyThresholds != undefined) {
      if (value > latencyThresholds.latent)
        return LATENT;
      else if ( value > (latencyThresholds.latent * LIMIT_RATIO) )
        return WARN;
    }

    return NOMINAL;
  }

}
