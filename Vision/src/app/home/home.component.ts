import { Component, OnInit } from '@angular/core';

import { DsnService } from '../dsn.service';

@Component({
  selector: 'app-home',
  templateUrl: './home.component.html',
  styleUrls: ['./home.component.scss']
})
export class HomeComponent implements OnInit {

  constructor(private dsn: DsnService) { }

  ngOnInit() {
    this.dsn.getStation('gdscc').subscribe(data => console.log(data));
  }

}
