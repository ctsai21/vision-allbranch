import { Component, Renderer2 } from '@angular/core';
import { VERSION } from '../environments/version';
import { StorageService } from './local-storage.service';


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
  constructor(private renderer: Renderer2, private storage: StorageService) {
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
    this.storage.store(LS_THEME_SELECTION, this.useDarkTheme.toString());
  }
}