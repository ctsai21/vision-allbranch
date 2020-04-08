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
    data: number[]
};