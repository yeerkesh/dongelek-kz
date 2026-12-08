import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { NavbarComponent } from './components/navbar/navbar.component';
import { AssistantComponent } from './components/assistant/assistant.component';
import { TPipe } from './pipes/t.pipe';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, NavbarComponent, AssistantComponent, TPipe],
  template: `
    <app-navbar></app-navbar>
    <main class="main-container">
      <router-outlet></router-outlet>
    </main>
    <footer class="site-footer">
      <span>{{ 'footer.copy' | t }}</span>
      <span class="credits">{{ 'footer.photos' | t }} {{ 'footer.model' | t }}</span>
    </footer>
    <app-assistant></app-assistant>
  `,
  styles: [`
    .main-container {
      max-width: 1240px;
      margin: 0 auto;
      padding: 24px 28px 64px;
      min-height: calc(100vh - 68px - 70px);
    }
    .site-footer {
      max-width: 1240px; margin: 0 auto; padding: 22px 28px 90px;
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px;
      border-top: 1px solid var(--line); color: var(--muted); font-size: 0.82rem;
      padding-right: 220px;
    }
    @media (max-width: 600px) {
      .main-container { padding: 16px 14px 48px; }
      .site-footer { padding: 18px 14px 90px; }
    }
  `]
})
export class App {}
