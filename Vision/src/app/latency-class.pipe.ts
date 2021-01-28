import { Pipe, PipeTransform } from '@angular/core';
import { ILatencyThresholds } from './latency-thresholds.model';
import { AppConfig } from './app.config';

// CSS class names
var NOMINAL = 'nominal';
var OFF_NOMINAL = 'off-nominal';
var LIMIT = 'limit';


@Pipe({
  name: 'latencyClass'
})
export class LatencyClassPipe implements PipeTransform {

  transform(value: number, path: string): string {
    let thresholds: ILatencyThresholds | undefined = AppConfig.settings.data.latencyThresholds[path];
    if (thresholds != undefined) {
      if (value > thresholds.latent) {
        return OFF_NOMINAL;
      } else if (value > thresholds.warn) {
        return LIMIT;
      }
    }
    return NOMINAL;
  }

}
