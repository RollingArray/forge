/**
 * ai-generation-configuration.service.ts
 * 
 * Author:
 * -------
 * FORGE Project
 * 
 * Purpose:
 * --------
 * Provides the frontend API service and types for AI generation configuration.
 * 
 * Responsibilities:
 * ------------------
 * - Define configuration response and override interfaces.
 * - Retrieve effective configuration for a data model.
 * - Save and reset data-model configuration through the backend API.
 */

import { HttpClient, HttpContext } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { ApiLoadingMessage } from '../enums/api-loading-message.enum';
import { API_LOADING_MESSAGE } from '../tokens/api-loading-message.token';

export type AIThinkingLevel = 'low' | 'medium' | 'high';

export interface AIGenerationOverrides {
  thinking_level: AIThinkingLevel | null;
  temperature: number | null;
  top_p: number | null;
  top_k: number | null;
}

export interface EffectiveAIGenerationConfiguration {
  provider: string;
  base_url: string;
  model: string;
  thinking_level: string;
  keep_alive: string;
  capability_timeout_seconds: number;
  generation_timeout_seconds: number;
  temperature: number | null;
  top_p: number | null;
  top_k: number | null;
}

export interface AIGenerationConfigurationResponse {
  effective: EffectiveAIGenerationConfiguration;
  overrides: AIGenerationOverrides;
}

@Injectable({ providedIn: 'root' })
export class AIGenerationConfigurationService {
  private readonly http = inject(HttpClient);
  private readonly apiBaseUrl = environment.apiBaseUrl;

  private endpoint(dataModelId: string): string {
    return `${this.apiBaseUrl}/data-models/${encodeURIComponent(dataModelId)}/ai-configuration`;
  }

  getConfiguration(dataModelId: string): Observable<AIGenerationConfigurationResponse> {
    return this.http.get<AIGenerationConfigurationResponse>(
      this.endpoint(dataModelId),
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingAIGenerationConfiguration,
        ),
      },
    );
  }

  saveConfiguration(
    dataModelId: string,
    overrides: AIGenerationOverrides,
  ): Observable<AIGenerationConfigurationResponse> {
    return this.http.put<AIGenerationConfigurationResponse>(
      this.endpoint(dataModelId),
      overrides,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.SavingAIGenerationConfiguration,
        ),
      },
    );
  }

  resetConfiguration(dataModelId: string): Observable<AIGenerationConfigurationResponse> {
    return this.http.delete<AIGenerationConfigurationResponse>(
      this.endpoint(dataModelId),
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.RestoringAIGenerationConfigurationDefaults,
        ),
      },
    );
  }
}
