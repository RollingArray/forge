/**
 * generation-analysis-stream.service.ts
 * 
 * Author:
 * -------
 * Ranjoy Sen
 * 
 * Purpose:
 * --------
 * Manages live status updates for independent generation analysis workflows.
 * 
 * Responsibilities:
 * -----------------
 * - Subscribe to analysis status events for a generation job.
 * - Manage reconnection and retry behavior for interrupted streams.
 * - Expose analysis updates to consuming frontend components.
 */

import { inject, Injectable } from '@angular/core';
import {
  Observable,
  Subscription,
} from 'rxjs';

import type { GenerationAnalysisStatusResponse } from '../../../core/interfaces/generation-analysis-status-response.interface';
import { GenerationService } from './generation.service';

const RETRY_DELAYS = [1000, 2000, 4000, 8000, 16000, 30000];
const STABLE_CONNECTION_MS = 30000;

type AnalysisType = 'validation' | 'quality';

@Injectable({
  providedIn: 'root',
})
export class GenerationAnalysisStreamService {
  private readonly generationService = inject(GenerationService);

  watch(
    dataModelId: string,
    jobId: string,
    analysisType: AnalysisType,
  ): Observable<GenerationAnalysisStatusResponse> {
    return new Observable<GenerationAnalysisStatusResponse>((observer) => {
      let disposed = false;
      let stopped = false;
      let currentRunId: string | null = null;
      let retryAttempt = 0;

      let statusSubscription: Subscription | null = null;
      let streamSubscription: Subscription | null = null;

      let retryTimer: ReturnType<typeof setTimeout> | null = null;
      let stabilityTimer: ReturnType<typeof setTimeout> | null = null;

      const isActive = (
        status: GenerationAnalysisStatusResponse,
      ): boolean =>
        status.status === 'QUEUED' || status.status === 'RUNNING';

      const isTerminal = (
        status: GenerationAnalysisStatusResponse,
      ): boolean =>
        status.status === 'COMPLETED' ||
        status.status === 'FAILED' ||
        status.status === 'NOT_RUN';

      const clearStabilityTimer = (): void => {
        if (stabilityTimer !== null) {
          clearTimeout(stabilityTimer);
          stabilityTimer = null;
        }
      };

      const clearRetryTimer = (): void => {
        if (retryTimer !== null) {
          clearTimeout(retryTimer);
          retryTimer = null;
        }
      };

      const finish = (): void => {
        if (stopped || disposed) return;

        stopped = true;
        clearRetryTimer();
        clearStabilityTimer();
        statusSubscription?.unsubscribe();
        streamSubscription?.unsubscribe();
        observer.complete();
      };

      const emitStatus = (
        status: GenerationAnalysisStatusResponse,
      ): boolean => {
        if (
          status.data_model_id !== dataModelId ||
          status.job_id !== jobId ||
          status.analysis_type !== analysisType
        ) {
          return false;
        }

        currentRunId = status.run_id;
        observer.next(status);

        if (isTerminal(status)) {
          finish();
          return false;
        }

        return isActive(status);
      };

      const getStatus = () =>
        analysisType === 'validation'
          ? this.generationService.getGenerationValidationStatus(
              dataModelId,
              jobId,
            )
          : this.generationService.getGenerationQualityStatus(
              dataModelId,
              jobId,
            );

      const connect = (): void => {
        if (
          disposed ||
          stopped ||
          streamSubscription ||
          !currentRunId
        ) {
          return;
        }

        let streamRunId = currentRunId;
        let firstEvent = true;

        clearStabilityTimer();

        streamSubscription =
          this.generationService
            .connectToGenerationAnalysisEvents(
              dataModelId,
              jobId,
              analysisType,
            )
            .subscribe({
              next: (status) => {
                if (disposed || stopped) return;

                if (
                  status.data_model_id !== dataModelId ||
                  status.job_id !== jobId ||
                  status.analysis_type !== analysisType
                ) {
                  return;
                }

                // The endpoint may have observed a newer attempt between
                // our status refresh and its initial snapshot.
                if (firstEvent) {
                  // Every active analysis attempt must have a run ID.
                  if (!status.run_id) return;

                  firstEvent = false;
                  streamRunId = status.run_id;
                  currentRunId = status.run_id;
                } else if (status.run_id !== streamRunId) {
                  // Never apply events from an unexpected attempt.
                  return;
                }

                if (!emitStatus(status)) return;

                if (stabilityTimer === null) {
                  stabilityTimer = setTimeout(() => {
                    retryAttempt = 0;
                    stabilityTimer = null;
                  }, STABLE_CONNECTION_MS);
                }
              },
              error: () => {
                streamSubscription = null;
                clearStabilityTimer();
                scheduleReconnect();
              },
              complete: () => {
                streamSubscription = null;
                clearStabilityTimer();

                if (!disposed && !stopped) {
                  scheduleReconnect();
                }
              },
            });
      };

      const refreshStatus = (): void => {
        if (disposed || stopped || statusSubscription) return;

        statusSubscription = getStatus().subscribe({
          next: (status) => {
            statusSubscription = null;

            if (!emitStatus(status)) return;

            if (!currentRunId) {
              scheduleReconnect();
              return;
            }

            connect();
          },
          error: () => {
            statusSubscription = null;
            scheduleReconnect();
          },
        });
      };

      const scheduleReconnect = (): void => {
        if (disposed || stopped || retryTimer !== null) return;

        const delay = RETRY_DELAYS[
          Math.min(retryAttempt, RETRY_DELAYS.length - 1)
        ];

        retryAttempt += 1;

        retryTimer = setTimeout(() => {
          retryTimer = null;
          refreshStatus();
        }, delay);
      };

      // Initial persisted status is authoritative. The stream is opened
      // only after confirming that an analysis attempt is active.
      refreshStatus();

      return () => {
        disposed = true;
        clearRetryTimer();
        clearStabilityTimer();
        statusSubscription?.unsubscribe();
        streamSubscription?.unsubscribe();
      };
    });
  }
}
