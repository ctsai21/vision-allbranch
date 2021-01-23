import { Pipe, PipeTransform } from '@angular/core';
import { INominalRange } from './nominal-range.model';
import { AppConfig } from './app.config';

// CSS class names
var NOMINAL = 'nominal';
var OFF_NOMINAL = 'off-nominal';
var LIMIT = 'limit';

// Values above this % will be tagged as near-limit
var LIMIT_RATIO = 0.9;


@Pipe({
  name: 'latencyClass'
})
export class LatencyClassPipe implements PipeTransform {

  transform(value: number, path: string): string {
    let nominalRange: INominalRange | undefined = AppConfig.settings.data.nominalRange[path];
    if (nominalRange != undefined) {
      if (value > nominalRange.max) {
        return OFF_NOMINAL;
      } else if (value > LIMIT_RATIO * nominalRange.max) {
        return LIMIT;
      }
    }
    return null;
  }

}
