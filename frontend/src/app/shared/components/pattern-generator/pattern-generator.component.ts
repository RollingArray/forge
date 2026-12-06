import {
  ChangeDetectionStrategy,
  Component,
  effect,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { PatternPreviewService } from '../../../core/services/pattern-preview.service';

@Component({
  selector: 'app-pattern-generator',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './pattern-generator.component.html',
  styleUrl: './pattern-generator.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PatternGeneratorComponent {
  private readonly previewService = inject(PatternPreviewService);

  readonly pattern = input('');
  readonly showValidation = input(false);
  readonly patternChange = output<string>();

  readonly previewValue = signal('Enter a pattern above');
  readonly previewError = signal<string | null>(null);
  readonly previewLoading = signal(false);

  readonly tokens = [
    {
      symbol: '#',
      meaning: 'Digit',
      example: '0 1 2 3 4 5 6 7 8 9',
    },
    {
      symbol: 'A',
      meaning: 'Uppercase letter',
      example: 'A B C D ... Z',
    },
    {
      symbol: 'a',
      meaning: 'Lowercase letter',
      example: 'a b c d ... z',
    },
    {
      symbol: 'X',
      meaning: 'Alphanumeric',
      example: 'A 7 x 9 B',
    },
  ];

  readonly examples = [
    {
      label: 'Work order number',
      description: 'Generate work orders using alternatives, year ranges and repetition.',
      pattern: 'WO-(ENG|MFG|Q\\A)-{2026..2030}-#{6}',
      output: 'WO-MFG-2028-483921',
    },
    {
      label: 'Product code',
      description: 'Generate product codes using alphabetic ranges and repetition.',
      pattern: 'PRD-{A..Z}{2}-{000001..999999}',
      output: 'PRD-KQ-004218',
    },
    {
      label: 'Country-based reference',
      description: 'Generate country-specific reference numbers.',
      pattern: '(IN|US|UK)-####',
      output: 'UK-0381',
    },
    {
      label: 'Revision identifier',
      description: 'Generate revision identifiers using alternatives.',
      pattern: 'REV-(\\A|B|C)-####',
      output: 'REV-B-7291',
    },
    {
      label: 'Date-shaped value',
      description: 'Combine numeric ranges to create date-shaped values.',
      pattern: '{2021..2030}-{01..12}-{01..31}',
      output: '2028-02-14',
    },
    {
      label: 'US date format',
      description: 'Generate dates using month, day and year ordering.',
      pattern: '{01..12}/{01..31}/{2021..2030}',
      output: '02/14/2028',
    },
    {
      label: 'European date format',
      description: 'Generate dates using day, month and year ordering.',
      pattern: '{01..31}-{01..12}-{2021..2030}',
      output: '14-02-2028',
    },
    {
      label: 'Slash-separated date',
      description: 'Generate year-first dates using forward slashes.',
      pattern: '{2021..2030}/{01..12}/{01..31}',
      output: '2028/02/14',
    },
    {
      label: 'Compact date',
      description: 'Generate date identifiers without separators.',
      pattern: '{2021..2030}{01..12}{01..31}',
      output: '20280214',
    },
    {
      label: 'Variable-length number',
      description: 'Generate numbers with variable digit lengths.',
      pattern: '#{2,6}',
      output: '48392',
    },
    {
      label: 'Literal hash identifier',
      description: 'Include a literal hash in an identifier.',
      pattern: 'PO-\\#-####',
      output: 'PO-#-4821',
    },
  ];

  private readonly previewEffect = effect((onCleanup) => {
    const pattern = this.pattern();

    console.log('[APG] Preview effect triggered:', JSON.stringify(pattern));

    if (!pattern.trim()) {
      this.previewValue.set('Enter a pattern above');
      this.previewError.set(null);
      this.previewLoading.set(false);
      return;
    }

    this.previewLoading.set(true);
    this.previewError.set(null);

    console.log('[APG] Calling preview API');

    const subscription = this.previewService.preview(pattern).subscribe({
      next: (response) => {
        console.log('[APG] API SUCCESS:', response);
        this.previewValue.set(response.preview_values[0] ?? 'No preview available');
        this.previewLoading.set(false);
      },
      error: (error: unknown) => {
        console.error('[APG] API ERROR:', error);
        this.previewValue.set('Preview unavailable');
        this.previewError.set(this.getErrorMessage(error));
        this.previewLoading.set(false);
      },
    });

    onCleanup(() => subscription.unsubscribe());
  });

  selectExample(pattern: string): void {
    this.updatePattern(pattern);
  }

  updatePattern(value: string): void {
    console.log('[APG] Pattern changed:', JSON.stringify(value));
    this.patternChange.emit(value);
  }

  previewPattern(pattern: string): string {
    return pattern.trim() ? this.previewValue() : 'Enter a pattern above';
  }

  private getErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      const detail = error.error?.detail;

      if (typeof detail === 'string') {
        return detail;
      }
    }

    return 'Unable to generate a pattern preview.';
  }
}
