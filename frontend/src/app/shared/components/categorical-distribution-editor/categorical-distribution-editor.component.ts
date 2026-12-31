import {
  ChangeDetectionStrategy,
  Component,
  input,
  output,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ForgeButtonComponent } from '../forge-button/forge-button.component';

export type CategoricalDistributionMode = 'EQUAL' | 'CUSTOM';

export interface CategoricalDistributionChange {
  mode: CategoricalDistributionMode;
  weights: number[];
}

@Component({
  selector: 'app-categorical-distribution-editor',
  standalone: true,
  imports: [FormsModule, ForgeButtonComponent],
  templateUrl: './categorical-distribution-editor.component.html',
  styleUrl: './categorical-distribution-editor.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CategoricalDistributionEditorComponent {
  readonly categories = input.required<readonly string[]>();
  readonly mode = input<CategoricalDistributionMode>('EQUAL');
  readonly weights = input<readonly number[]>([]);

  readonly distributionChange =
    output<CategoricalDistributionChange>();

  get total(): number {
    return this.weights().reduce((sum, weight) => sum + weight, 0);
  }

  get remaining(): number {
    return 100 - this.total;
  }

  get isValid(): boolean {
    const weights = this.weights();

    return (
      weights.length === this.categories().length &&
      weights.every(
        (weight) =>
          Number.isInteger(weight) && weight >= 0 && weight <= 100,
      ) &&
      this.total === 100
    );
  }

  getWeight(index: number): number {
    return this.weights()[index] ?? 0;
  }

  enableCustomDistribution(): void {
    const count = this.categories().length;

    if (count === 0) {
      return;
    }

    const base = Math.floor(100 / count);
    const remainder = 100 - base * count;

    const weights = this.categories().map(
      (_, index) => base + (index < remainder ? 1 : 0),
    );

    this.distributionChange.emit({
      mode: 'CUSTOM',
      weights,
    });
  }

  setWeight(index: number, value: number | string): void {
    const parsed = Number(value);

    if (!Number.isFinite(parsed)) {
      return;
    }

    const weights = [...this.weights()];

    if (index < 0 || index >= weights.length) {
      return;
    }

    weights[index] = Math.max(0, Math.min(100, Math.round(parsed)));

    this.distributionChange.emit({
      mode: 'CUSTOM',
      weights,
    });
  }

  resetToEqual(): void {
    this.distributionChange.emit({
      mode: 'EQUAL',
      weights: [],
    });
  }
}
