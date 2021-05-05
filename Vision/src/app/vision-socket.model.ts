export enum VisionMsgTypes {
    SUBSCRIBE = 'subscribe',
    UNSUBSCRIBE = 'unsubscribe'
};

export interface VisionMsg {
    type: VisionMsgTypes,
    message: any
};

export interface VisionUpdate {
    channel: string,
    data: VisionDatum
};

export interface VisionDatum {
    msg_time: number,
    telem_type: string,
    data: number,
    index?: number,
}
