import { Component, OnInit, OnDestroy, ViewChild } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { MatButtonToggle } from '@angular/material/button-toggle';
import { MatChip, MatChipList } from '@angular/material/chips';
import { DsnService } from '../../dsn.service';
import { Spacecraft } from '../../spacecraft.model';
import { filter } from 'rxjs/operators';


export interface SpacecraftRoute {
  sid: string,
  scid: string
}

@Component({
  selector: 'app-spacecraft',
  templateUrl: './spacecraft.component.html',
  styleUrls: ['./spacecraft.component.scss'],
  host: { 'class': 'main-content' }
})
export class SpacecraftComponent implements OnInit, OnDestroy {
  public spacecraft: Spacecraft = {id: '', name: ''};
  public scid: string;
  public sid: string;
  public selectedFilters = [];
  public filteredStreamList = [];

  constructor(private dsn: DsnService, private route: ActivatedRoute) {}

  getStreamIndex(stream) {
    return stream.stream_id;
  }

  filterStreams() {
    if (this.selectedFilters.length) {
      this.filteredStreamList = this.spacecraft.streams.filter(stream => {
        const typesFound = {};
        for (let i = 0; i < this.selectedFilters.length; i++) {
          const filterType = this.selectedFilters[i].type;
          if (!typesFound.hasOwnProperty(filterType)) {
            typesFound[filterType] = false;
          }
          if (stream[filterType] === this.selectedFilters[i].value) {
            typesFound[filterType] = true;
          }
        }
        for (const filterType in typesFound) {
          if (!typesFound[filterType]) {
            return false;
          }
        }
        return true;
      });
    } else {
      this.filteredStreamList = this.spacecraft.streams;
    }
  }

  onFilterChange(filters) {
    this.selectedFilters = filters;
    this.filterStreams();
  }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      this.sid = params.get('sid');
      this.scid = params.get('scid');
      this.dsn.getSpacecraft(this.scid).subscribe((data: Spacecraft)=>{
        this.spacecraft = data;
        this.filteredStreamList = data.streams;
        this.filterStreams();
        console.debug('spacecraft %s:', this.scid, data);
      });
    });
  }

  ngOnDestroy() {
  }
}
