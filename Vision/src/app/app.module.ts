import { BrowserModule } from '@angular/platform-browser';
import { APP_INITIALIZER } from '@angular/core';
import { NgModule } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClientModule } from '@angular/common/http';
import { FlexLayoutModule } from '@angular/flex-layout';
import { ChartsModule } from 'ng2-charts';
import { NgxChartsModule } from '@swimlane/ngx-charts';
import { NgApexchartsModule } from "ng-apexcharts";

import { MaterialModule } from './material-module';

import { AppRoutingModule } from './app-routing.module';
import { AppComponent } from './app.component';
import { HomeComponent } from './home/home.component';
import { NavMenuComponent } from './nav-menu/nav-menu.component';
import { StationComponent } from './station/station.component';
import { StationRoutingModule } from './station/station-routing.module';
import { SpacecraftComponent } from './station/spacecraft/spacecraft.component';
import { VisionStreamComponent } from './vision-stream/vision-stream.component';
import { StreamFilterPipe } from './stream-filter.pipe';
import { AppConfig } from './app.config';
import { LatencyClassPipe } from './latency-class.pipe';
import { StreamContainerComponent } from './station/spacecraft/stream-container/stream-container.component';

export function initializeApp(appConfig: AppConfig) {
  return () => appConfig.load();
}

@NgModule({
  declarations: [
    AppComponent,
    HomeComponent,
    NavMenuComponent,
    StationComponent,
    SpacecraftComponent,
    VisionStreamComponent,
    StreamFilterPipe,
    LatencyClassPipe,
    StreamContainerComponent
  ],
  imports: [
    AppRoutingModule,
    BrowserModule,
    FlexLayoutModule,
    FormsModule,
    HttpClientModule,
    MaterialModule,
    StationRoutingModule,
    ChartsModule,
    NgxChartsModule,
    NgApexchartsModule
  ],
  providers: [
    AppConfig,
    {
      provide: APP_INITIALIZER,
      useFactory: initializeApp,
      deps: [AppConfig], multi: true
    }
  ],
  bootstrap: [AppComponent]
})
export class AppModule { }
