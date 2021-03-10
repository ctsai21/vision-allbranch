import { Pipe, PipeTransform } from '@angular/core';
import { stdin } from 'process';

@Pipe({
  name: 'streamFilter'
})
export class StreamFilterPipe implements PipeTransform {
  /**
   * Pipe to filter streams by parameters such as station ID and spacecraft ID.
   * @param streams List of stream info objects to filter
   * @param filter Object containing stream parameters to filter by
   */

  transform(streams, filter: {stid?: string, scid?: string}): any {
    if (typeof streams === 'undefined') {
      return [];
    }
    let out = streams;
    if (filter.stid) {
      out = out.filter(stream => stream.stream_id.includes('@' + filter.stid.toLowerCase()));
    }
    if (filter.scid) {
      out = out.filter(stream => stream.stream_id.split('.')[0] === filter.scid);
    }
    return out;
  }

}
