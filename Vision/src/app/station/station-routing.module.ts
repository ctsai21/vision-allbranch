import { NgModule } from '@angular/core';
import { Routes, RouterModule } from '@angular/router';

import { StationComponent } from './station.component';
import { SpacecraftComponent } from './spacecraft/spacecraft.component';

export const STATION_ROUTES: Routes = [
    { path: 'station/:sid', component: StationComponent },
    { path: 'station/:sid/:scid', component: SpacecraftComponent },
];

@NgModule({
    imports: [
        RouterModule.forChild(STATION_ROUTES)
    ],
    exports: [
        RouterModule
    ]
})
export class StationRoutingModule { }
