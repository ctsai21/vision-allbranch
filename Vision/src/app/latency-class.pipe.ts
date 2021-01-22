import { Pipe, PipeTransform } from '@angular/core';
import { INominalRange } from './nominal-range.model';
import { AppConfig } from './app.config';

var NOMINAL = '';
var OFF_NOMINAL = 'off-nominal';
var LIMIT = 'limit';

@Pipe({
  name: 'latencyClass'
})
export class LatencyClassPipe implements PipeTransform {

  transform(value: number, path: string): string {
    let nominalRange: INominalRange | undefined = AppConfig.settings.data.nominalRange[path];
    if (nominalRange != undefined) {
      if (value > nominalRange.max) {
        return
      }
    }
    return null;
  }

}
