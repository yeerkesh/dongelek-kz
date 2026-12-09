import { Pipe, PipeTransform, inject } from '@angular/core';
import { I18nService } from '../services/i18n.service';

/** City names are stored once (in English, like "Almaty"); this shows them in the current language.
 *  A city the list does not know is shown as it was typed.  Usage: {{ car.city | city }} */
const CITIES: Record<string, { ru: string; kk: string }> = {
  'almaty': { ru: 'Алматы', kk: 'Алматы' },
  'astana': { ru: 'Астана', kk: 'Астана' },
  'shymkent': { ru: 'Шымкент', kk: 'Шымкент' },
  'karaganda': { ru: 'Караганда', kk: 'Қарағанды' },
  'aktobe': { ru: 'Актобе', kk: 'Ақтөбе' },
  'atyrau': { ru: 'Атырау', kk: 'Атырау' },
  'pavlodar': { ru: 'Павлодар', kk: 'Павлодар' },
  'ust-kamenogorsk': { ru: 'Усть-Каменогорск', kk: 'Өскемен' },
  'taraz': { ru: 'Тараз', kk: 'Тараз' },
  'kostanay': { ru: 'Костанай', kk: 'Қостанай' },
  'semey': { ru: 'Семей', kk: 'Семей' },
  'aktau': { ru: 'Актау', kk: 'Ақтау' },
  'kyzylorda': { ru: 'Кызылорда', kk: 'Қызылорда' },
  'oral': { ru: 'Уральск', kk: 'Орал' },
  'petropavl': { ru: 'Петропавловск', kk: 'Петропавл' },
  'turkestan': { ru: 'Туркестан', kk: 'Түркістан' },
  'konaev': { ru: 'Конаев', kk: 'Қонаев' },
  'balkhash': { ru: 'Балхаш', kk: 'Балқаш' },
};

export function cityName(city: string | null | undefined, lang: string): string {
  if (!city) return '';
  const known = CITIES[city.trim().toLowerCase()];
  if (!known || lang === 'en') return city;
  return lang === 'kk' ? known.kk : known.ru;
}

@Pipe({ name: 'city', standalone: true, pure: false })
export class CityPipe implements PipeTransform {
  private i18n = inject(I18nService);
  transform(city: string | null | undefined): string { return cityName(city, this.i18n.lang()); }
}
