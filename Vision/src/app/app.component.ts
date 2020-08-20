import { Component, Renderer2 } from '@angular/core';

import { VERSION } from '../environments/version';
import { VisionSocketService } from './vision-socket.service';
import { DsnService } from './dsn.service';

/**
 * Key to store theme selection setting under in local storage
 */
const LS_THEME_SELECTION = 'theme.selection';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss']
})
export class AppComponent {
  constructor(private renderer: Renderer2) {
    console.log('version:', this.version);
    this.useDarkTheme = localStorage.getItem(LS_THEME_SELECTION) === 'true';
    this.toggleTheme();
  }
  title = 'Vision';
  version = VERSION;
  opened: boolean = true;
  useDarkTheme = true;
  closeSidenav() {
    this.opened = false;
  }
  openSidenav() {
    this.opened = true;
  }
  toggleSidenav() {
    this.opened = !this.opened;
  }
  toggleTheme() {
    if (this.useDarkTheme) {
      this.renderer.addClass(document.body, 'dark-theme');
    } else {
      this.renderer.removeClass(document.body, 'dark-theme');
    }
    localStorage.setItem(LS_THEME_SELECTION, this.useDarkTheme.toString());
  }
}
