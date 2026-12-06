import { HttpClient, HttpContext } from '@angular/common/http';
import { API_LOADING_SKIP } from '../tokens/api-loading-skip.token';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface PatternPreviewResponse {
  valid: boolean;
  preview_values: string[];
}

@Injectable({ providedIn: 'root' })
export class PatternPreviewService {
  private readonly http = inject(HttpClient);

  preview(pattern: string): Observable<PatternPreviewResponse> {
    const url = `${environment.apiBaseUrl}/patterns/preview`;
    const payload = {
      pattern,
      sample_count: 1,
    };

    console.log('[APG] Service invoked:', JSON.stringify(pattern));
    console.log('[APG] HTTP POST:', url);
    console.log('[APG] HTTP payload:', payload);

    return this.http.post<PatternPreviewResponse>(url, payload, {
      context: new HttpContext().set(API_LOADING_SKIP, true),
    });
  }
}
