import { TestBed } from '@angular/core/testing';

import { DsnService } from './dsn.service';

describe('DsnService', () => {
  beforeEach(() => TestBed.configureTestingModule({}));

  it('should be created', () => {
    const service: DsnService = TestBed.get(DsnService);
    expect(service).toBeTruthy();
  });
});
