import { Pipe, PipeTransform } from '@angular/core';
import { stdin } from 'process';

@Pipe({
  name: 'streamFilter'
})
export class StreamFilterPipe implements PipeTransform {
  /**
   * Pipe to filter stream IDs by parameters such as station ID and spacecraft ID.
   * @param streamIds List of streamIds to filter
   * @param filter Object containing stream parameters to filter by
   */

  transform(streamIds: string[], filter: {stid?: string, scid?: string}): any {
    if (typeof streamIds === 'undefined') {
      return [];
    }
    let out = streamIds;
    if (filter.stid) {
      out = out.filter(streamId => streamId.includes('@' + filter.stid.toLowerCase()));
    }
    if (filter.scid) {
      out = out.filter(streamId => streamId.split('.')[0] === filter.scid);
    }
    return out;
  }

}
