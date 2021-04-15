import { NgModule } from '@angular/core';
import { Routes, RouterModule } from '@angular/router';
import { HistoryComponent } from './history/history.component';

import { HomeComponent } from './home/home.component';

const routes: Routes = [
  {
    path: '', component: HomeComponent, data: {
      order: 0,
      text: 'Home',
      icon: 'web'
    }
  },
  {
    path: 'history', component: HistoryComponent, data: {
      order: 1,
      text: 'Historical Data',
      icon: 'web'
    }
  },
];

@NgModule({
  imports: [RouterModule.forRoot(routes, { relativeLinkResolution: 'legacy' })],
  exports: [RouterModule]
})
export class AppRoutingModule { }
