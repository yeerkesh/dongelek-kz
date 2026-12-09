import { Component, OnInit, ChangeDetectorRef, DestroyRef, inject } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { catchError, of, switchMap } from 'rxjs';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { DatePipe } from '@angular/common';
import { CarService } from '../../services/car.service';
import { AuthService } from '../../services/auth.service';
import { I18nService } from '../../services/i18n.service';
import { TPipe } from '../../pipes/t.pipe';
import { CityPipe, cityName } from '../../pipes/city.pipe';
import { PricePipe } from '../../pipes/price.pipe';
import { Car } from '../../interfaces/car.interface';
import { IconComponent } from '../icon/icon.component';

interface Spec { label: string; value: string; }

@Component({
  selector: 'app-car-detail',
  standalone: true,
  imports: [CityPipe, IconComponent, TPipe, PricePipe, FormsModule, RouterLink, DatePipe],
  templateUrl: './car-detail.component.html',
  styleUrl: './car-detail.component.css'
})
export class CarDetailComponent implements OnInit {
  private i18n = inject(I18nService);

  car: Car | null = null;
  isLoading = true;
  errorMessage = '';
  successMessage = '';

  selectedPhoto = 0;
  /** id and photo of the card that was clicked: shown at once while the ad loads */
  carId = 0;
  previewPhoto = '';

  phone = '';
  phoneLoading = false;
  phoneError = '';

  showMessageBox = false;
  messageText = '';
  sendingMessage = false;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private carService: CarService,
    public auth: AuthService,
    private cdr: ChangeDetectorRef
  ) {}

  private destroyRef = inject(DestroyRef);

  ngOnInit(): void {
    // Angular reuses this page when we go from one car to another (/cars/1 -> /cars/2),
    // so we listen to the id in the address instead of reading it only once.
    this.route.paramMap.pipe(
      switchMap(params => {
        this.resetState();
        this.carId = Number(params.get('id'));
        this.previewPhoto = (history.state && history.state.photo) || '';
        // an error must not stop listening, otherwise the next car would not open
        return this.carService.getCar(Number(params.get('id'))).pipe(catchError(() => of(null)));
      }),
      takeUntilDestroyed(this.destroyRef)
    ).subscribe(car => {
      this.car = car;
      if (!car) this.errorMessage = this.i18n.t('error.adNotFound');
      this.isLoading = false;
      this.cdr.detectChanges();
    });
  }

  /** clears everything that belongs to the previous car */
  private resetState(): void {
    this.car = null;
    this.isLoading = true;
    this.errorMessage = '';
    this.successMessage = '';
    this.selectedPhoto = 0;
    this.phone = '';
    this.phoneError = '';
    this.showMessageBox = false;
    this.messageText = '';
    window.scrollTo({ top: 0 });
    this.cdr.detectChanges();
  }

  get isOwner(): boolean {
    return !!this.car && this.auth.isLoggedIn() && this.auth.getUserId() === this.car.owner;
  }

  /** main photo first, then the additional ones */
  get photos(): string[] {
    if (!this.car) return [];
    const list: string[] = [];
    if (this.car.image_url) list.push(this.car.image_url);
    for (const url of this.car.images ?? []) list.push(url);
    return list;
  }

  /** the table of characteristics (only the rows that are filled in) */
  get specs(): Spec[] {
    const c = this.car;
    if (!c) return [];
    const t = (key: string) => this.i18n.t(key);
    const rows: Spec[] = [];

    if (c.city) rows.push({ label: t('detail.city'), value: cityName(c.city, this.i18n.lang()) });
    if (c.body_type) rows.push({ label: t('detail.body'), value: t('body.' + c.body_type) });
    if (c.engine_volume) {
      const fuel = c.fuel_type ? ` (${t('fuel.' + c.fuel_type)})` : '';
      rows.push({ label: t('detail.engine'), value: c.engine_volume.toFixed(1) + fuel });
    }
    rows.push({
      label: t('detail.mileage'),
      value: `${c.mileage.toLocaleString('ru-RU')} ${t('common.km')}`
    });
    if (c.transmission) rows.push({ label: t('detail.transmission'), value: t('tr.' + c.transmission) });
    if (c.drive) rows.push({ label: t('detail.drive'), value: t('drive.' + c.drive) });
    if (c.steering) rows.push({ label: t('detail.steering'), value: t('steer.' + c.steering) });
    rows.push({
      label: t('detail.customs'),
      value: t(c.customs_cleared === false ? 'common.no' : 'common.yes')
    });
    return rows;
  }

  selectPhoto(index: number): void {
    this.selectedPhoto = index;
  }

  step(delta: number): void {
    const n = this.photos.length;
    if (n > 1) this.selectedPhoto = (this.selectedPhoto + delta + n) % n;
  }

  showPhone(): void {
    if (!this.car || this.phoneLoading) return;
    this.phoneLoading = true;
    this.phoneError = '';
    this.carService.getCarPhone(this.car.id).subscribe({
      next: res => { this.phone = res.phone; this.phoneLoading = false; this.cdr.detectChanges(); },
      error: (err: HttpErrorResponse) => {
        this.phoneError = this.i18n.t(err.status === 429 ? 'error.tooMany' : 'error.phoneFail');
        this.phoneLoading = false;
        this.cdr.detectChanges();
      }
    });
  }

  deleteCar(): void {
    if (!this.car || !confirm(this.i18n.t('confirm.deleteAd'))) return;
    this.carService.deleteCar(this.car.id).subscribe({
      next: () => this.router.navigate(['/my-cars']),
      error: () => { this.errorMessage = this.i18n.t('error.delete'); this.cdr.detectChanges(); }
    });
  }

  sendMessage(): void {
    if (!this.car || !this.messageText.trim()) return;
    this.sendingMessage = true;
    this.errorMessage = '';
    this.carService.sendMessage({
      receiver: this.car.owner,
      car: this.car.id,
      text: this.messageText
    }).subscribe({
      next: () => {
        this.successMessage = this.i18n.t('msg.messageSent');
        this.messageText = '';
        this.sendingMessage = false;
        this.cdr.detectChanges();
      },
      error: (err: HttpErrorResponse) => {
        this.errorMessage = this.i18n.t(err.status === 429 ? 'error.tooMany' : 'error.sendFail');
        this.sendingMessage = false;
        this.cdr.detectChanges();
      }
    });
  }
}
