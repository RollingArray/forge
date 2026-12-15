/**
 * analysis-progress.component.ts
 * 
 * Author:
 * -------
 * Ranjoy Sen
 * 
 * Purpose:
 * --------
 * Defines the view model and component for analysis progress display.
 * 
 * Responsibilities:
 * -----------------
 * - Define the analysis progress data contract.
 * - Accept progress information from the consuming workflow.
 * - Provide the typed data used by the progress template.
 */

import { CommonModule } from '@angular/common';
import { Component, Input, ChangeDetectionStrategy } from '@angular/core';

export interface AnalysisProgressView {
  stage: string;
  status: 'STARTED' | 'PROGRESS' | 'COMPLETED' | 'FAILED';
  message: string;
  entity: string | null;
  completed: number | null;
  total: number | null;
  unit: string | null;
  updated_at: string;
}

@Component({
  selector: 'app-analysis-progress',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './analysis-progress.component.html',
  styleUrl: './analysis-progress.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AnalysisProgressComponent {
  @Input({ required: true }) progress!: AnalysisProgressView;
}
