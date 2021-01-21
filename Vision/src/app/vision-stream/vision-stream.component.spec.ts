import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';

import { VisionStreamComponent } from './vision-stream.component';

describe('VisionStreamComponent', () => {
  let component: VisionStreamComponent;
  let fixture: ComponentFixture<VisionStreamComponent>;

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      declarations: [ VisionStreamComponent ]
    })
    .compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(VisionStreamComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
