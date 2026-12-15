/**
 * generation.service.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Provides frontend API operations for generation jobs and generated artifacts.
 *
 * Responsibilities:
 * -----------------
 * - Submit and control generation jobs through the backend API.
 * - Retrieve job status, execution context, checkpoints and artifacts.
 * - Expose generation and artifact data through typed observables.
 */

import { inject, Injectable } from '@angular/core';
import { HttpClient, HttpContext, HttpParams } from '@angular/common/http';
import { map, Observable } from 'rxjs';
import { SseService } from '../../../core/services/sse.service';
import { GenerationCheckpoint } from '../../../core/interfaces/generation-checkpoint.interface';
import type { GenerationArtifactDataPage } from '../../../core/interfaces/generation-artifact-data-page.interface';
import type { GenerationArtifactPreview } from '../../../core/interfaces/generation-artifact-preview.interface';
import type { GenerationArtifact } from '../../../core/interfaces/generation-artifact.interface';
import { environment } from '../../../../environments/environment';
import { ApiLoadingMessage } from '../../../core/enums/api-loading-message.enum';
import { API_LOADING_MESSAGE } from '../../../core/tokens/api-loading-message.token';
import type { ExecutionContextResponse } from '../../../core/interfaces/execution-context-response.interface';
import type { GenerationActivityEvent } from '../../../core/interfaces/generation-activity-event.interface';
import type { GenerationAnalysisStatusResponse } from '../../../core/interfaces/generation-analysis-status-response.interface';
import type { GenerationChunkCommittedEvent } from '../../../core/interfaces/generation-chunk-committed-event.interface';
import type { GenerationChunkProgressEvent } from '../../../core/interfaces/generation-chunk-progress-event.interface';
import type { GenerationCompletedEvent } from '../../../core/interfaces/generation-completed-event.interface';
import type { GenerationControlEvent } from '../../../core/interfaces/generation-control-event.interface';
import type { GenerationEntityCompletedEvent } from '../../../core/interfaces/generation-entity-completed-event.interface';
import type { GenerationExecutionSummaryResponse } from '../../../core/interfaces/generation-execution-summary-response.interface';
import type { GenerationJobResponse } from '../../../core/interfaces/generation-job-response.interface';
import type { GenerationQualityResponse } from '../../../core/interfaces/generation-quality-response.interface';
import type { GenerationReadiness } from '../../../core/interfaces/generation-readiness.interface';
import type { GenerationSemanticCallProgressEvent } from '../../../core/interfaces/generation-semantic-call-progress-event.interface';
import type { GenerationSseEvent } from '../../../core/interfaces/generation-sse-event.type';
import type { GenerationValidationResponse } from '../../../core/interfaces/generation-validation-response.interface';


@Injectable({
  providedIn: 'root',
})
export class GenerationService {
  private readonly http = inject(HttpClient);
  private readonly sse = inject(SseService);
  private readonly apiBaseUrl = environment.apiBaseUrl;

  getGenerationReadiness(
    dataModelId: string,
  ): Observable<GenerationReadiness> {
    return this.http.get<GenerationReadiness>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/readiness`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationReadiness,
        ),
      },
    );
  }

  createGenerationJob(
    dataModelId: string,
  ): Observable<GenerationJobResponse> {
    return this.http.post<GenerationJobResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation`,
      {},
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.CreatingGenerationJob,
        ),
      },
    );
  }


  startGenerationJob(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationJobResponse> {
    return this.http.post<GenerationJobResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/start`,
      {},
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.StartingGeneration,
        ),
      },
    );
  }


  getExecutionContext(): Observable<ExecutionContextResponse> {
    return this.http.get<ExecutionContextResponse>(
      `${this.apiBaseUrl}/data-models/execution-context`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingDataModels,
        ),
      },
    );
  }

  listGenerationJobs(
    dataModelId: string,
  ): Observable<GenerationJobResponse[]> {
    return this.http.get<GenerationJobResponse[]>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation`,
    );
  }

  getGenerationJob(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationJobResponse> {
    return this.http.get<GenerationJobResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationJob,
        ),
      },
    );
  }

  getGenerationExecution(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationExecutionSummaryResponse> {
    return this.http.get<GenerationExecutionSummaryResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/execution/summary`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationExecution,
        ),
      },
    );
  }

  getGenerationValidation(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationValidationResponse> {
    return this.http.get<GenerationValidationResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/validation`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationValidationReport,
        ),
      },
    );
  }

  runGenerationValidation(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationAnalysisStatusResponse> {
    return this.http.post<GenerationAnalysisStatusResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/validation`,
      {},
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.StartingGenerationValidation,
        ),
      },
    );
  }

  getGenerationValidationStatus(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationAnalysisStatusResponse> {
    return this.http.get<GenerationAnalysisStatusResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/validation/status`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationValidationStatus,
        ),
      },
    );
  }

  runGenerationQuality(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationAnalysisStatusResponse> {
    return this.http.post<GenerationAnalysisStatusResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/quality`,
      {},
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.StartingGenerationQuality,
        ),
      },
    );
  }

  getGenerationQualityStatus(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationAnalysisStatusResponse> {
    return this.http.get<GenerationAnalysisStatusResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/quality/status`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationQualityStatus,
        ),
      },
    );
  }

  getGenerationQuality(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationQualityResponse> {
    return this.http.get<GenerationQualityResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/quality`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationQualityReport,
        ),
      },
    );
  }

  pauseGenerationJob(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationJobResponse> {
    return this.http.post<GenerationJobResponse>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/pause`,
      {},
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.PausingGeneration,
        ),
      },
    );
  }

  connectToGenerationAnalysisEvents(
    dataModelId: string,
    jobId: string,
    analysisType: 'validation' | 'quality',
  ): Observable<GenerationAnalysisStatusResponse> {
    return this.sse
      .connect(
        `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/${analysisType}/events`,
      )
      .pipe(
        map((event) => {
          if (
            event.type !== 'ANALYSIS_SNAPSHOT' &&
            event.type !== 'ANALYSIS_STATUS'
          ) {
            throw new Error(
              `Unsupported analysis SSE event: ${event.type}`,
            );
          }

          return JSON.parse(
            event.data,
          ) as GenerationAnalysisStatusResponse;
        }),
      );
  }

  connectToGenerationEvents(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationSseEvent> {
    return this.sse
      .connect(
        `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/events`,
      )
      .pipe(
        map((event) => {
          if (event.type === 'JOB_SNAPSHOT') {
            return {
              type: 'JOB_SNAPSHOT',
              data: JSON.parse(event.data) as GenerationJobResponse,
            };
          }

          if (event.type === 'GENERATION_STARTED') {
            return {
              type: 'GENERATION_STARTED',
              data: JSON.parse(event.data) as GenerationJobResponse,
            };
          }

          if (event.type === 'CHUNK_COMMITTED') {
            return {
              type: 'CHUNK_COMMITTED',
              data: JSON.parse(
                event.data,
              ) as GenerationChunkCommittedEvent,
            };
          }

          if (event.type === 'CHUNK_PROGRESS') {
            return {
              type: 'CHUNK_PROGRESS',
              data: JSON.parse(
                event.data,
              ) as GenerationChunkProgressEvent,
            };
          }

          if (event.type === 'SEMANTIC_CALL_PROGRESS') {
            return {
              type: 'SEMANTIC_CALL_PROGRESS',
              data: JSON.parse(
                event.data,
              ) as GenerationSemanticCallProgressEvent,
            };
          }

          if (event.type === 'GENERATION_ACTIVITY') {
            return {
              type: 'GENERATION_ACTIVITY',
              data: JSON.parse(
                event.data,
              ) as GenerationActivityEvent,
            };
          }

          if (event.type === 'ENTITY_COMPLETED') {
            return {
              type: 'ENTITY_COMPLETED',
              data: JSON.parse(
                event.data,
              ) as GenerationEntityCompletedEvent,
            };
          }

          if (event.type === 'GENERATION_COMPLETED') {
            return {
              type: 'GENERATION_COMPLETED',
              data: JSON.parse(
                event.data,
              ) as GenerationCompletedEvent,
            };
          }

          if (event.type === 'GENERATION_PAUSED') {
            return {
              type: 'GENERATION_PAUSED',
              data: JSON.parse(event.data) as GenerationControlEvent,
            };
          }

          if (event.type === 'GENERATION_CANCELLED') {
            return {
              type: 'GENERATION_CANCELLED',
              data: JSON.parse(event.data) as GenerationControlEvent,
            };
          }

          throw new Error(
            `Unsupported generation SSE event: ${event.type}`,
          );
        }),
      );
  }

  getGenerationCheckpoint(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationCheckpoint> {
    return this.http.get<GenerationCheckpoint>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/checkpoint`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGenerationCheckpoint,
        ),
      },
    );
  }

  getGenerationArtifacts(
    dataModelId: string,
    jobId: string,
  ): Observable<GenerationArtifact[]> {
    return this.http.get<GenerationArtifact[]>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/artifacts`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGeneratedFiles,
        ),
      },
    );
  }

  getGenerationArtifactPreview(
    dataModelId: string,
    jobId: string,
    entityName: string,
  ): Observable<GenerationArtifactPreview> {
    return this.http.get<GenerationArtifactPreview>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/artifacts/${encodeURIComponent(entityName)}/preview`,
      {
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingArtifactPreview,
        ),
      },
    );
  }


  getGenerationArtifactData(
    dataModelId: string,
    jobId: string,
    entityName: string,
    offset: number,
    limit: number,
    search: string,
  ): Observable<GenerationArtifactDataPage> {
    const params = new HttpParams()
      .set('offset', offset)
      .set('limit', limit)
      .set('search', search);

    return this.http.get<GenerationArtifactDataPage>(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/artifacts/${encodeURIComponent(entityName)}/data`,
      {
        params,
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.LoadingGeneratedFileData,
        ),
      },
    );
  }

  downloadGenerationArtifact(
    dataModelId: string,
    jobId: string,
    entityName: string,
  ): Observable<Blob> {
    return this.http.get(
      `${this.apiBaseUrl}/data-models/${dataModelId}/generation/${jobId}/artifacts/${encodeURIComponent(entityName)}/download`,
      {
        responseType: 'blob',
        context: new HttpContext().set(
          API_LOADING_MESSAGE,
          ApiLoadingMessage.DownloadingGeneratedFile,
        ),
      },
    );
  }

}
