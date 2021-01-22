import { LatencyClassPipe } from './latency-class.pipe';

describe('LatencyClassPipe', () => {
  it('create an instance', () => {
    const pipe = new LatencyClassPipe();
    expect(pipe).toBeTruthy();
  });
});
