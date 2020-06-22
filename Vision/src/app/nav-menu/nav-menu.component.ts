import { Component, OnInit } from '@angular/core';
import { NestedTreeControl } from '@angular/cdk/tree';
import { MatTreeNestedDataSource } from '@angular/material/tree';

import { forkJoin, of, timer } from 'rxjs';
import { map, tap, mergeMap } from 'rxjs/operators';

import { DsnService } from '../dsn.service';

/**
 * Food data with nested structure.
 * Each node has a name and an optiona list of children.
 */
interface NavNode {
  name: string;
  data: {
    routerLink: string,
    icon?: string,
    flag?: string
  }
  children?: NavNode[];
}

const TREE_DATA: NavNode[] = [];

const TREE_DATA2: NavNode[] = [
  {
    name: 'Goldstone',
    data: {
      routerLink: 'station/gdscc',
      flag: 'us'
    },
    children: [
      {
        name: 'HYB2',
        data: {
          routerLink: 'station/gdscc/hyb2'
        }
      }, {
        name: 'VGR1',
        data: {
          routerLink: 'station/gdscc/vgr1'
        }
      }, {
        name: 'VGR2',
        data: {
          routerLink: 'station/gdscc/vgr2'
        }
      },
    ]
  }, {
    name: 'Canberra',
    data: {
      routerLink: 'station/cdscc',
      flag: 'au'
    },
    children: [
      {
        name: 'MSL',
        data: {
          routerLink: 'station/cdscc/msl',
        },
        children: [
          {
            name: 'Realtime',
            data: {
              routerLink: 'station/cdscc/msl/rt',
              icon: 'sync'
            },
          }, {
            name: 'Telemetry',
            data: {
              routerLink: 'station/cdscc/msl/telem',
              icon: 'leak_add'
            },
          },
        ]
      }, {
        name: 'JWST',
        data: {
          routerLink: 'station/cdscc/jwst',
        },
        children: [
          {
            name: 'Realtime',
            data: {
              routerLink: 'station/cdscc/jwst/rt',
              icon: 'sync'
            },
          }, {
            name: 'Telemetry',
            data: {
              routerLink: 'station/cdscc/jwst/telem',
              icon: 'leak_add'
            },
          },
        ]
      },
    ]
  }, {
    name: 'Madrid',
    data: {
      routerLink: 'station/mdscc',
      flag: 'es'
    },
    children: [
      {
        name: 'SPP',
        data: {
          routerLink: 'station/mdscc/spp',
        },
        children: [
          {
            name: 'Realtime',
            data: {
              routerLink: 'station/mdscc/spp/rt',
              icon: 'sync'
            },
          }, {
            name: 'Telemetry',
            data: {
              routerLink: 'station/mdscc/spp/telem',
              icon: 'leak_add'
            },
          },
        ]
      }
    ]
  }
];

@Component({
  selector: 'app-nav-menu',
  templateUrl: './nav-menu.component.html',
  styleUrls: ['./nav-menu.component.scss']
})
export class NavMenuComponent implements OnInit {

  treeControl = new NestedTreeControl<NavNode>(node => node.children);
  dataSource = new MatTreeNestedDataSource<NavNode>();

  constructor(private dsn: DsnService) {
    this.dataSource.data = TREE_DATA;
  }

  hasChild = (_: number, node: NavNode) => !!node.children && node.children.length > 0;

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
          routerLink: 'station/' + key,
          flag: data[key].country
        },
        children: [],
      };
      tree_data.push(station);
    }
    return of(tree_data);
  }

  /**
   * Generates Observable<NavNode[]> from /stations REST endpoint data.
   * @param data Raw output of /stations endpoint
   */
  // fetchSpacecrafts(data: []) {
  //   for (let key in data) {
  //   }
  //   return scids.map(scid => {
  //     this.dsn.getSpacecraft(scid)
  //       .pipe(
  //         map((sc_data: { name: string, id: string }) => {
  //           return {
  //             name: sc_data.name,
  //             data: {
  //               routerLink: 'station/' + stid + '/' + sc_data.name
  //             }
  //           }
  //         })
  //       );
  //   });
  // }

  collectSpacecrafts(stations) {
    const scids = [];
    for (const stid in stations) {
      const station = stations[stid];
      console.log('Station:', station);
      // console.log(`Getting spacecraft IDs for ${station.id}...`);
      if (station.scid) {
        scids.push(...station.scid.filter(scid => !scids.includes(scid)));
      } else {
        console.debug(`${station.id} has no spacecraft.`);
      }
    }
    return forkJoin(
      of(stations),
      ...scids.map(scid => this.dsn.getSpacecraft(scid))
    );
  }

  injectSpacecraftObjects([stations, ...spacecrafts]) {
    // console.log('stations:', stations);
    // console.log('spacecrafts:', spacecrafts);
    stations.forEach(station => {
      station.spacecrafts = spacecrafts.filter(sc => station.scid.includes(sc.id));
    });
    return stations;
  }

  ngOnInit() {
    timer(0, 500)
      .pipe(
        mergeMap(() => this.dsn.getStations()),
        mergeMap(this.collectSpacecrafts),
        map(this.injectSpacecraftObjects),
        tap(data => console.log(`TREE_DATA:`, data)),
        // tap((data:NavNode[]) => {this.dataSource.data = data})
      )
      .subscribe(console.log);
  }

}
