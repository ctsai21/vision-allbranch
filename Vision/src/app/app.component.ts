import { Component, Renderer2 } from '@angular/core';
import { VERSION } from '../environments/version';
import { StorageService } from './local-storage.service';
import { AppConfig } from './app.config';
import { IAnnouncement } from './app-config.model';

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
    // Display announcement banner if the "announcement" key in config is set.
    // Announcement config must implement IAnnouncement
    if (AppConfig.settings.announcement !== undefined) {
      this.announcement = AppConfig.settings.announcement;
    }
  }
  announcement: null | IAnnouncement = null;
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