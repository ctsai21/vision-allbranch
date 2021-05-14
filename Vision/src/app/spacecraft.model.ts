import { Stream } from './stream.model';

export class Spacecraft {
    id: string;
    name: string;
    display_name?: string;
    operator?: string[];
    streams?: Stream[];
    image?: string;
    station?: string[];
}
