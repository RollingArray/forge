import { Component, OnInit, signal } from '@angular/core';

@Component({
  selector: 'app-login-shell',
  standalone: true,
  templateUrl: './login-shell.component.html',
  styleUrl: './login-shell.component.css',
})
export class LoginShellComponent implements OnInit {
  applicationVersion = signal('Development build');

  currentYear = new Date().getFullYear();

  ngOnInit(): void {
    void this.loadBuildMetadata();
  }

  private async loadBuildMetadata(): Promise<void> {
    try {
      const response = await fetch('/forge-build.json', {
        cache: 'no-store',
      });

      if (!response.ok) {
        return;
      }

      const metadata: unknown = await response.json();

      if (!metadata || typeof metadata !== 'object') {
        return;
      }

      const version = (metadata as { application_version?: unknown }).application_version;

      if (typeof version === 'string' && version.trim()) {
        this.applicationVersion.set(version.trim());
      }
    } catch {
      // Keep the Development build fallback.
    }
  }

  toggleTheme(): void {
    console.log('FORGE theme toggle');
  }
}
