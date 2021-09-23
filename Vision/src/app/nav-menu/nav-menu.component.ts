import { Component, OnInit, ViewChild } from '@angular/core';
import { NestedTreeControl } from '@angular/cdk/tree';
import { MatTreeNestedDataSource, MatTree } from '@angular/material/tree';

import { forkJoin, of, timer } from 'rxjs';
import { map, tap, mergeMap } from 'rxjs/operators';

import { DsnService } from '../dsn.service';

interface NavNode {
  name: string;
  data: {
    routerLink: string,
    icon?: string,
    flag?: string
  },
  index: string,
  children?: NavNode[],
  childCount?: number,
  expanded?: boolean
}

const TREE_DATA: NavNode[] = [];

@Component({
  selector: 'app-nav-menu',
  templateUrl: './nav-menu.component.html',
  styleUrls: ['./nav-menu.component.scss']
})
export class NavMenuComponent implements OnInit {
  @ViewChild('matTree') tree: MatTree<any>;
  treeControl = new NestedTreeControl<NavNode>(node => node.children);
  dataSource = new MatTreeNestedDataSource<NavNode>();
  expansionStates = new Map<string, boolean>();

  constructor(private dsn: DsnService) {
    this.dataSource.data = TREE_DATA;
  }

  hasChild = (_: number, node: NavNode) => !!node.children;

  /**
   * Generates Observable<NavNode[]> from /stations REST endpoint data.
   * 
   * This function only generates the root station nodes without spacecraft child nodes.
   * @param data Raw output of /stations endpoint
   */
  convertToTree(data: {}) {
    const tree_data = [];
    for (let key in data) {
      const station = {
        name: data[key].name ? data[key].name : key,
        data: {
          type: 'station',
          routerLink: 'station/' + key,
          flag: data[key].country
        },
        childCount: data[key].spacecrafts.length,
        children: [],
        index: key
      };
      if (data[key].spacecrafts) {
        data[key].spacecrafts.forEach(sc => {
          station.children.push({
            name: sc.name,
            index: key + '.' + sc.id,
            data: {
              type: 'spacecraft',
              routerLink: 'station/' + key + '/' + sc.id
            }
          })
        });
      }
      tree_data.push(station);
    }
    tree_data.forEach((node:NavNode) => {
      console.log('%s has %i spacecraft', node.index, node.childCount)
    })
    return tree_data;
  }

  collectSpacecrafts(stations) {
    const scids = [];
    for (const stid in stations) {
      const station = stations[stid];
      if (station.scid) {
        if (typeof station.scid === 'string') {
          station.scid = [station.scid];
        }
        scids.push(...station.scid.filter(scid => !scids.includes(scid)));
      } else {
        station.scid = [];
      }
    }
    return forkJoin(
      of(stations),
      ...scids.map(scid => this.dsn.getSpacecraft(scid))
    );
  }

  injectSpacecraftObjects([stations, ...spacecrafts]) {
    for (const stid in stations) {
      const station = stations[stid];
      station.spacecrafts = spacecrafts.filter(sc => station.scid.includes(sc.id));
    }
    return stations;
  }

  ngOnInit() {
    timer(0, 5000)
      .pipe(
        mergeMap(() => this.dsn.getStations()),
        mergeMap(stations => this.collectSpacecrafts(stations)),
        map(this.injectSpacecraftObjects.bind(this)),
        map(this.convertToTree.bind(this))
      )
      .subscribe((data: NavNode[]) => {
        this.saveExpansionStates(this.dataSource.data);
        this.dataSource.data = [];
        this.dataSource.data = data;
        this.applyExpansionStates(data);
        console.log(data);
        this.tree.renderNodeChanges(this.dataSource.data);
      });
  }

  saveExpansionStates(data: NavNode[]) {
    data.forEach(node => {
      this.expansionStates.set(node.index, this.treeControl.isExpanded(node));
    });
  }

  applyExpansionStates(data: NavNode[]) {
    data.forEach(node => {
      node.expanded = this.expansionStates.get(node.index);
      if (node.expanded) {
        this.treeControl.expand(node);
      }
    });
  }

  getStationIndex(i, station) {
    const index = station.index;
    return index;
  }

}
