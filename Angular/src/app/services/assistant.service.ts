import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface AssistantFilters {
  brands: string[];
  models: string[];
  body_types: string[];
  fuel_types: string[];
  transmissions: string[];
  drive: string;
  cities: string[];
  price_min: number | null;
  price_max: number | null;
  year_min: number | null;
  year_max: number | null;
  mileage_max: number | null;
  preferences: string[];
}

export interface AssistantCar {
  id: number;
  title: string;
  brand_name: string;
  price: number;
  year: number;
  mileage: number;
  image_url: string;
  city: string;
  reason: string;
}

export interface AssistantAnswer {
  mode: 'ai' | 'basic';
  kind: 'search' | 'chat';   // chat = a short answer without a search (unclear or off-topic message)
  reply: string;
  filters: AssistantFilters;
  relaxed: string[];
  cars: AssistantCar[];
  total: number;
}

/** Talks to the AI assistant on the server (POST /api/assistant/). */
@Injectable({ providedIn: 'root' })
export class AssistantService {
  private api = '/api/assistant/';

  constructor(private http: HttpClient) {}

  status(): Observable<{ ai_enabled: boolean }> {
    return this.http.get<{ ai_enabled: boolean }>(this.api);
  }

  ask(message: string, lang: string, filters: AssistantFilters | null, history: string[]): Observable<AssistantAnswer> {
    return this.http.post<AssistantAnswer>(this.api, { message, lang, filters, history });
  }
}
