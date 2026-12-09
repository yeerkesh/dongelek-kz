import { Directive, ElementRef, Input, OnChanges, OnDestroy, inject } from '@angular/core';

/**
 * Shows a number that rolls to its new value instead of jumping
 * (the "rolling numbers" principle): <dt [appCountUp]="cars.length"></dt>
 * It writes straight into the element, so it does not need change detection.
 */
@Directive({ selector: '[appCountUp]', standalone: true })
export class CountUpDirective implements OnChanges, OnDestroy {
  @Input('appCountUp') value = 0;
  @Input() countUpMs = 600;

  private el = inject(ElementRef<HTMLElement>);
  private shown = 0;
  private frame = 0;

  ngOnChanges(): void {
    cancelAnimationFrame(this.frame);
    const from = this.shown;
    const to = Number(this.value) || 0;
    const reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced || from === to) { this.draw(to); return; }
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min((now - start) / this.countUpMs, 1);
      const eased = 1 - Math.pow(1 - t, 3);            // fast at first, soft at the end
      this.draw(Math.round(from + (to - from) * eased));
      if (t < 1) this.frame = requestAnimationFrame(tick);
    };
    this.frame = requestAnimationFrame(tick);
  }

  ngOnDestroy(): void { cancelAnimationFrame(this.frame); }

  private draw(n: number): void {
    this.shown = n;
    this.el.nativeElement.textContent = n.toLocaleString('ru-RU');
  }
}
