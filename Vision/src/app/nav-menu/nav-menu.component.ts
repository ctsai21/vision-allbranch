import { Component, OnInit } from '@angular/core';
import { NestedTreeControl } from '@angular/cdk/tree';
import { MatTreeNestedDataSource } from '@angular/material/tree';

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

const TREE_DATA: NavNode[] = [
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

  constructor() {
    this.dataSource.data = TREE_DATA;
  }

  hasChild = (_: number, node: NavNode) => !!node.children && node.children.length > 0;

  ngOnInit() {
  }

}
