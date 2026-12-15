/**
 * generation-sse-event.type.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationSseEvent type used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the permitted values or structure for GenerationSseEvent.
 * - Provide a shared type contract for consuming application modules.
 * - Keep type definitions independent of runtime implementation.
 */

import type { GenerationActivityEvent } from './generation-activity-event.interface';
import type { GenerationChunkCommittedEvent } from './generation-chunk-committed-event.interface';
import type { GenerationChunkProgressEvent } from './generation-chunk-progress-event.interface';
import type { GenerationCompletedEvent } from './generation-completed-event.interface';
import type { GenerationControlEvent } from './generation-control-event.interface';
import type { GenerationEntityCompletedEvent } from './generation-entity-completed-event.interface';
import type { GenerationJobResponse } from './generation-job-response.interface';
import type { GenerationSemanticCallProgressEvent } from './generation-semantic-call-progress-event.interface';

export type GenerationSseEvent =
  | {
      type: 'JOB_SNAPSHOT';
      data: GenerationJobResponse;
    }
  | {
      type: 'GENERATION_STARTED';
      data: GenerationJobResponse;
    }
  | {
      type: 'CHUNK_COMMITTED';
      data: GenerationChunkCommittedEvent;
    }
  | {
      type: 'SEMANTIC_CALL_PROGRESS';
      data: GenerationSemanticCallProgressEvent;
    }
  | {
      type: 'CHUNK_PROGRESS';
      data: GenerationChunkProgressEvent;
    }
  | {
      type: 'GENERATION_ACTIVITY';
      data: GenerationActivityEvent;
    }
  | {
      type: 'ENTITY_COMPLETED';
      data: GenerationEntityCompletedEvent;
    }
  | {
      type: 'GENERATION_COMPLETED';
      data: GenerationCompletedEvent;
    }
  | {
      type: 'GENERATION_PAUSED';
      data: GenerationControlEvent;
    }
  | {
      type: 'GENERATION_CANCELLED';
      data: GenerationControlEvent;
    };
