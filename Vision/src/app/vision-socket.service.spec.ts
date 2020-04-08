import { TestBed } from '@angular/core/testing';

import { VisionSocketService } from './vision-socket.service';

describe('VisionSocketService', () => {
  beforeEach(() => TestBed.configureTestingModule({}));

  it('should be created', () => {
    const service: VisionSocketService = TestBed.get(VisionSocketService);
    expect(service).toBeTruthy();
  });
});
