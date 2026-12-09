import { ChangeDetectorRef, Component, ElementRef, OnInit, ViewChild, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AssistantCar, AssistantFilters, AssistantService } from '../../services/assistant.service';
import { I18nService } from '../../services/i18n.service';
import { TPipe } from '../../pipes/t.pipe';
import { CityPipe } from '../../pipes/city.pipe';
import { PricePipe } from '../../pipes/price.pipe';
import { IconComponent } from '../icon/icon.component';

interface ChatItem {
  role: 'user' | 'bot';
  text: string;
  cars?: AssistantCar[];
  chips?: string[];
  total?: number;
  error?: boolean;
}

const STORAGE_KEY = 'assistant-chat';
const MAX_LENGTH = 500;

/** Floating AI assistant: the person describes a car, the server finds real ads. */
@Component({
  selector: 'app-assistant',
  standalone: true,
  imports: [CityPipe, IconComponent, FormsModule, TPipe, PricePipe],
  templateUrl: './assistant.component.html',
  styleUrl: './assistant.component.css'
})
export class AssistantComponent implements OnInit {
  private api = inject(AssistantService);
  private router = inject(Router);
  private cdr = inject(ChangeDetectorRef);   // the app has no zone.js: redraw by hand after HTTP
  i18n = inject(I18nService);

  @ViewChild('scroller') scroller?: ElementRef<HTMLElement>;
  @ViewChild('box') box?: ElementRef<HTMLTextAreaElement>;

  open = false;
  aiEnabled: boolean | null = null;
  input = '';
  busy = false;
  /** while waiting for the answer the panel says what it is doing right now (feels faster than one static line) */
  thinkingStep = 0;
  private thinkingTimer?: ReturnType<typeof setInterval>;
  items: ChatItem[] = [];
  filters: AssistantFilters | null = null;
  readonly maxLength = MAX_LENGTH;
  readonly examples = ['assistant.example1', 'assistant.example2', 'assistant.example3'];

  ngOnInit(): void {
    try {
      const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || 'null');
      if (saved && Array.isArray(saved.items)) {
        this.items = saved.items;
        this.filters = saved.filters ?? null;
        this.open = !!saved.open;
      }
    } catch { /* ignore broken storage */ }
    if (this.open) this.loadStatus();
  }

  toggle(): void {
    this.open = !this.open;
    this.save();
    if (this.open) {
      this.loadStatus();
      setTimeout(() => { this.box?.nativeElement.focus(); this.scrollDown(); });
    }
  }

  newSearch(): void {
    this.items = [];
    this.filters = null;
    this.save();
    this.box?.nativeElement.focus();
  }

  useExample(key: string): void {
    this.input = this.i18n.t(key);
    this.send();
  }

  onKey(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.send();
    }
  }

  send(): void {
    const text = this.input.trim();
    if (!text || this.busy) return;
    if (text.length > MAX_LENGTH) {
      this.items.push({ role: 'bot', text: this.i18n.t('assistant.tooLong'), error: true });
      this.scrollDown();
      return;
    }
    const history = this.items.filter(i => i.role === 'user').map(i => i.text).slice(-6);
    this.items.push({ role: 'user', text });
    this.input = '';
    this.busy = true;
    this.startThinking();
    this.scrollDown();

    this.api.ask(text, this.i18n.lang(), this.filters, history).subscribe({
      next: answer => {
        this.busy = false;
        this.stopThinking();
        this.aiEnabled = answer.mode === 'ai';
        this.filters = answer.filters;
        this.items.push({
          role: 'bot',
          text: answer.reply,
          cars: answer.cars,
          chips: answer.kind === 'search' ? this.describe(answer.filters) : [],
          total: answer.total
        });
        this.save();
        this.cdr.detectChanges();
        this.scrollDown();
      },
      error: (err: HttpErrorResponse) => {
        this.busy = false;
        this.stopThinking();
        const key = err.status === 429 ? 'assistant.tooMany' : 'assistant.error';
        this.items.push({ role: 'bot', text: this.i18n.t(key), error: true });
        this.cdr.detectChanges();
        this.scrollDown();
      }
    });
  }

  private startThinking(): void {
    this.thinkingStep = 0;
    clearInterval(this.thinkingTimer);
    this.thinkingTimer = setInterval(() => {
      if (this.thinkingStep < 2) { this.thinkingStep++; this.cdr.detectChanges(); }
    }, 1100);
  }

  private stopThinking(): void { clearInterval(this.thinkingTimer); }

  openCar(car: AssistantCar): void {
    this.router.navigate(['/cars', car.id]);
    this.open = false;        // the conversation is kept: the button opens it again
    this.save();
  }

  /** Short labels of what the assistant understood ("SUV", "up to 12 000 000 ₸"...). */
  private describe(f: AssistantFilters): string[] {
    const t = (key: string, v?: string | number) => this.i18n.t(key, v === undefined ? undefined : { v });
    const money = (n: number) => Math.round(n).toLocaleString('ru-RU').replace(/ /g, ' ');
    const chips: string[] = [...f.brands, ...f.models.map(m => m.toUpperCase() === m ? m : m.charAt(0).toUpperCase() + m.slice(1))];
    f.body_types.forEach(b => chips.push(t('body.' + b)));
    f.fuel_types.forEach(x => chips.push(t('fuel.' + x)));
    if (f.transmissions.length) {
      chips.push(f.transmissions.includes('manual') && f.transmissions.length === 1 ? t('assistant.f.manual')
        : f.transmissions.length >= 3 ? t('assistant.f.auto') : f.transmissions.map(x => t('tr.' + x)).join(', '));
    }
    if (f.drive === 'full') chips.push(t('assistant.f.driveFull'));
    if (f.drive === 'front') chips.push(t('assistant.f.driveFront'));
    if (f.drive === 'rear') chips.push(t('assistant.f.driveRear'));
    if (f.price_min) chips.push(t('assistant.f.priceMin', money(f.price_min)));
    if (f.price_max) chips.push(t('assistant.f.priceMax', money(f.price_max)));
    if (f.year_min) chips.push(t('assistant.f.yearMin', f.year_min));
    if (f.year_max) chips.push(t('assistant.f.yearMax', f.year_max));
    if (f.mileage_max) chips.push(t('assistant.f.mileageMax', money(f.mileage_max)));
    chips.push(...f.cities);
    return chips;
  }

  private loadStatus(): void {
    if (this.aiEnabled !== null) return;
    this.api.status().subscribe({
      next: s => { this.aiEnabled = s.ai_enabled; this.cdr.detectChanges(); },
      error: () => {}
    });
  }

  private save(): void {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({
        items: this.items.slice(-30), filters: this.filters, open: this.open
      }));
    } catch { /* ignore */ }
  }

  private scrollDown(): void {
    setTimeout(() => {
      const el = this.scroller?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
    });
  }
}
