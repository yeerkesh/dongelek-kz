import { inject } from '@angular/core';
import { I18nService } from '../../services/i18n.service';
import { TPipe } from '../../pipes/t.pipe';
import { CityPipe } from '../../pipes/city.pipe';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { CarService } from '../../services/car.service';
import { Car, CarBrand } from '../../interfaces/car.interface';
import { PricePipe } from '../../pipes/price.pipe';
import { DigitsDirective } from '../../directives/digits.directive';
import { CountUpDirective } from '../../directives/count-up.directive';
import { Component, OnInit, ChangeDetectorRef, ElementRef, ViewChild, CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { IconComponent } from '../icon/icon.component';
import { cachedModelUrl } from '../../services/model-cache';

const MODEL_URL = 'assets/models/car.glb';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CityPipe, IconComponent, TPipe, FormsModule, RouterLink, PricePipe, DigitsDirective, CountUpDirective],
  schemas: [CUSTOM_ELEMENTS_SCHEMA],   // <model-viewer> is a web component, not an Angular one
  templateUrl: './home.component.html',
  styleUrl: './home.component.css'
})
export class HomeComponent implements OnInit {
  private i18n = inject(I18nService);
  private route = inject(ActivatedRoute);
  cars: Car[] = [];
  brands: CarBrand[] = [];
  filteredCars: Car[] = [];

  selectedBrand: number | '' = '';
  minPrice: number | '' = '';
  maxPrice: number | '' = '';
  searchQuery = '';
  selectedBody = '';
  sort: 'new' | 'cheap' | 'expensive' = 'new';
  readonly bodies = ['sedan', 'suv', 'hatchback', 'wagon', 'coupe', 'minivan', 'pickup'];

  /** the 3D car on the first screen (Mercedes-Benz S-Class W223 Brabus): three paint colours are built into the model file */
  readonly variants = [
    { name: 'Obsidian Black', key: 'home.colorBlack', color: '#141416' },
    { name: 'Diamond White', key: 'home.colorWhite', color: '#e9e8e3' },
    { name: 'Hyacinth Red', key: 'home.colorRed', color: '#7a1420' },
  ];
  variant = 'Obsidian Black';
  carReady = false;
  carProgress = 0;
  /** blob URL of the model, read from the browser cache (or downloaded once) */
  modelSrc: string | null = null;

  @ViewChild('results') results?: ElementRef<HTMLElement>;

  isLoading = false;
  errorMessage = '';

  constructor(private carService: CarService, private cdr: ChangeDetectorRef) {
}

  ngOnInit(): void {
    // the 3D viewer (Google model-viewer + three.js) is big, so it is loaded only on this page
    // the model's geometry is meshopt-compressed; model-viewer has the decoder built in and only
    // needs a script URL to "load" first, so we point it at a tiny local file instead of a CDN
    const w = window as unknown as { ModelViewerElement?: Record<string, unknown> };
    w.ModelViewerElement = { ...w.ModelViewerElement, meshoptDecoderLocation: 'assets/models/meshopt-ready.js' };
    import('@google/model-viewer').then(() => {
      // model-viewer lowers the render resolution (down to 50%) when the frame rate drops, which makes
      // the car's edges jagged; keep full resolution, a single car is light enough for that
      const MV = customElements.get('model-viewer') as unknown as { minimumRenderScale: number } | undefined;
      if (MV) MV.minimumRenderScale = 1;
    }).catch(() => { this.carReady = true; this.cdr.detectChanges(); });
    // the model file itself: downloaded once, then kept in the browser (see services/model-cache.ts)
    cachedModelUrl(MODEL_URL, share => this.setCarProgress(share * 80)).then(src => {
      this.modelSrc = src;
      this.cdr.detectChanges();
    });
    // a brand chosen in the search results arrives as /home?brand=ID
    this.route.queryParamMap.subscribe(params => {
      const brand = params.get('brand');
      this.selectedBrand = brand ? +brand : '';
      this.applyFilters();
    });
    this.carService.getBrands().subscribe({
      next: b => { this.brands = b; this.cdr.detectChanges(); },
      error: () => this.errorMessage = this.i18n.t('error.loadBrands')
    });
    this.loadCars();
  }

  loadCars(): void {
    this.isLoading = true;
    this.errorMessage = '';
    this.carService.getCars().subscribe({
      next: cars => {
        this.cars = cars;
        this.applyFilters();
        this.isLoading = false;
	this.cdr.detectChanges();
      },
      error: () => {
        this.errorMessage = this.i18n.t('error.loadCars');
        this.isLoading = false;
	this.cdr.detectChanges();
      }	
    });
  }

  applyFilters(): void {
    const list = this.cars.filter(car => {
      const matchBrand = this.selectedBrand === '' || car.brand === +this.selectedBrand;
      const matchMin = this.minPrice === '' || car.price >= +this.minPrice;
      const matchMax = this.maxPrice === '' || car.price <= +this.maxPrice;
      const matchBody = !this.selectedBody || car.body_type === this.selectedBody;
      const matchSearch = !this.searchQuery ||
        car.title.toLowerCase().includes(this.searchQuery.toLowerCase());
      return matchBrand && matchMin && matchMax && matchBody && matchSearch;
    });
    if (this.sort === 'cheap') list.sort((a, b) => a.price - b.price);
    else if (this.sort === 'expensive') list.sort((a, b) => b.price - a.price);
    else list.sort((a, b) => (b.created_at || '').localeCompare(a.created_at || '') || b.id - a.id);
    this.filteredCars = list;
  }

  onCarProgress(event: Event): void {
    const p = (event as CustomEvent<{ totalProgress: number }>).detail?.totalProgress ?? 0;
    this.setCarProgress(80 + p * 20);   // first 80% is the download, the rest is model-viewer preparing the model
  }

  private setCarProgress(percent: number): void {
    const value = Math.round(percent);
    if (value > this.carProgress) { this.carProgress = value; this.cdr.detectChanges(); }
  }

  onCarLoaded(): void {
    this.carReady = true;
    this.cdr.detectChanges();
  }

  setVariant(name: string): void {
    this.variant = name;
    this.cdr.detectChanges();
  }

  setBody(body: string): void {
    this.selectedBody = body;
    this.applyFilters();
  }

  scrollToResults(): void {
    this.results?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  get hasFilters(): boolean {
    return this.selectedBrand !== '' || this.minPrice !== '' || this.maxPrice !== '' || !!this.selectedBody;
  }

  get cityCount(): number {
    return new Set(this.cars.map(c => c.city).filter(Boolean)).size;
  }

  get brandCount(): number {
    return new Set(this.cars.map(c => c.brand)).size;
  }

  resetFilters(): void {
    this.selectedBrand = '';
    this.minPrice = '';
    this.maxPrice = '';
    this.searchQuery = '';
    this.selectedBody = '';
    this.applyFilters();
  }

  getBrandName(brandId: number): string {
    return this.brands.find(b => b.id === brandId)?.name || '';
  }
}
