import { async, ComponentFixture, TestBed } from '@angular/core/testing';

import { VisionStreamComponent } from './vision-stream.component';

describe('VisionStreamComponent', () => {
  let component: VisionStreamComponent;
  let fixture: ComponentFixture<VisionStreamComponent>;

  beforeEach(async(() => {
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
