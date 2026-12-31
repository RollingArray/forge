import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  effect,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ForgeSpecificationField } from '../../../../core/interfaces/forge-specification-field.interface';
import { AIFieldProposal } from '../../../../core/interfaces/ai-field-proposal.interface';
import { AIService } from '../../../../core/services/ai.service';
import { compareExactDecimals } from '../../../../shared/utils/exact-decimal';
import { FieldAiAssistPanelComponent } from '../field-ai-assist-panel/field-ai-assist-panel.component';
import { ChoiceCardComponent } from '../../../../shared/components/choice-card/choice-card.component';
import { DistributionPreviewComponent } from '../../../../shared/components/distribution-preview/distribution-preview.component';
import { FormDialogComponent } from '../../../../shared/components/form-dialog/form-dialog.component';
import { ConfirmationDialogComponent } from '../../../../shared/components/confirmation-dialog/confirmation-dialog.component';
import { FieldParameterHeaderComponent } from '../../../../shared/components/field-parameter-header/field-parameter-header.component';
import { PatternGeneratorComponent } from '../../../../shared/components/pattern-generator/pattern-generator.component';
import { SemanticGeneratorComponent } from '../../../../shared/components/semantic-generator/semantic-generator.component';
import { ChoiceDividerComponent } from '../../../../shared/components/choice-divider/choice-divider.component';
import {
  CategoricalDistributionChange,
  CategoricalDistributionEditorComponent,
} from '../../../../shared/components/categorical-distribution-editor/categorical-distribution-editor.component';


export type FieldType =
  | 'IDENTIFIER'
  | 'STRING'
  | 'INTEGER'
  | 'DECIMAL'
  | 'BOOLEAN'
  | 'CATEGORICAL';

export type FieldDraft = {
  name: string;
  type: FieldType;
  identity?: {
    strategy: 'SEQUENTIAL_ID';
    start: number;
  };
  generation?: {
    strategy: 'RANDOM';
    distribution?: string;
    generator?: string;
    parameters?: Record<string, unknown>;
  };
};

@Component({
  selector: 'app-model-studio-field-dialog',
  standalone: true,
  imports: [
    FormsModule,
    FormDialogComponent,
    ConfirmationDialogComponent,
    FieldAiAssistPanelComponent,
    PatternGeneratorComponent,
    SemanticGeneratorComponent,
    FieldParameterHeaderComponent,
    ChoiceCardComponent,
    DistributionPreviewComponent,
    ChoiceDividerComponent,
    CategoricalDistributionEditorComponent,
  ],
  templateUrl: './field-dialog.component.html',
  styleUrl: './field-dialog.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FieldDialogComponent {
  private readonly aiService = inject(AIService);
  private readonly destroyRef = inject(DestroyRef);

  readonly dataModelId = input.required<string>();
  readonly field = input<ForgeSpecificationField | null>(null);
  readonly entityName = input.required<string>();

  readonly saved = output<FieldDraft>();
  readonly proposalAccepted = output<void>();
  readonly closed = output<void>();
  readonly deleteRequested = output<void>();
  readonly deleteBusy = input(false);
  readonly deleteError = input<string | null>(null);
  readonly saveErrors = input<string[]>([]);
  readonly deleteConfirmation = signal(false);

  readonly name = signal('');
  readonly type = signal<FieldType>('STRING');
  readonly startingNumber = signal(1);

  readonly distribution = signal('');
  readonly generator = signal('');

  readonly minimum = signal('');
  readonly maximum = signal('');
  readonly precision = signal('');
  readonly scale = signal('');
  readonly pattern = signal('');
  readonly semanticDescription = signal('');
  readonly semanticMode = signal<'UNIQUE' | 'VOCABULARY'>(
    'VOCABULARY',
  );
  readonly characterSet = signal<'ALPHA' | 'DIGITS' | 'ALPHANUMERIC'>(
    'ALPHANUMERIC',
  );
  readonly minimumLength = signal('');
  readonly maximumLength = signal('');

  readonly categoricalValues = signal('');
  readonly categoricalCustomDistribution = signal(false);
  readonly categoricalWeights = signal<number[]>([]);

  readonly showValidation = signal(false);

  readonly aiCapabilityChecking = signal(true);
  readonly aiAvailable = signal(false);
  readonly aiModel = signal<string | null>(null);
  readonly aiMode = signal<string | null>(null);
  readonly aiCapabilityMessage = signal(
    'FORGE AI field authoring is available.',
  );

  readonly aiPrompt = signal('');
  readonly aiGenerating = signal(false);
  readonly aiProposal = signal<AIFieldProposal | null>(null);
  readonly aiProposalId = signal<string | null>(null);
  readonly aiProposalMessage = signal('');
  readonly aiProposalStatus = signal<
    'PROPOSE' | 'CLARIFY' | 'UNSUPPORTED' | null
  >(null);
  readonly aiProposalError = signal('');


  constructor() {
    effect(() => {
      const field = this.field();

      this.reset();

      if (!field) {
        return;
      }

      this.name.set(field.name);
      this.type.set(field.type as FieldType);
      this.startingNumber.set(field.identity?.start ?? 1);

      const generation = field.generation;
      if (!generation) {
        return;
      }

      this.distribution.set(generation.distribution ?? '');
      this.generator.set(
        typeof generation.generator === 'string'
          ? generation.generator
          : '',
      );

      const parameters = generation.parameters ?? {};

      this.precision.set(
        parameters['precision'] !== undefined
          ? String(parameters['precision'])
          : '',
      );
      this.scale.set(
        parameters['scale'] !== undefined
          ? String(parameters['scale'])
          : '',
      );

      this.minimum.set(
        parameters['minimum'] !== undefined
          ? String(parameters['minimum'])
          : '',
      );

      this.maximum.set(
        parameters['maximum'] !== undefined
          ? String(parameters['maximum'])
          : '',
      );

      this.pattern.set(
        typeof parameters['pattern'] === 'string'
          ? parameters['pattern']
          : '',
      );

      this.semanticDescription.set(
        typeof parameters['description'] === 'string'
          ? parameters['description']
          : '',
      );
      this.semanticMode.set(
        parameters['mode'] === 'UNIQUE' ? 'UNIQUE' : 'VOCABULARY',
      );

      this.characterSet.set(
        (parameters['character_set'] as
          | 'ALPHA'
          | 'DIGITS'
          | 'ALPHANUMERIC'
          | undefined) ?? 'ALPHANUMERIC',
      );

      this.minimumLength.set(
        parameters['minimum_length'] !== undefined
          ? String(parameters['minimum_length'])
          : '',
      );

      this.maximumLength.set(
        parameters['maximum_length'] !== undefined
          ? String(parameters['maximum_length'])
          : '',
      );

      const values = parameters['values'];

      this.categoricalValues.set(
        Array.isArray(values)
          ? values.map((value) => String(value)).join(', ')
          : '',
      );

      this.loadCategoricalWeights(
        parameters['weights'],
        Array.isArray(values) ? values.length : 0,
      );
    });

    this.loadAiCapabilities();
  }

  get isEditMode(): boolean {
    return this.field() !== null;
  }

  get title(): string {
    return this.isEditMode ? 'Edit Field' : 'Add Field';
  }

  get submitLabel(): string {
    return this.isEditMode ? 'Save Changes' : 'Add Field';
  }

  get showDistribution(): boolean {
    return (
      this.type() === 'INTEGER' ||
      this.type() === 'DECIMAL'
    );
  }

  get showStringGenerator(): boolean {
    return this.type() === 'STRING';
  }

  get showParameters(): boolean {
    if (this.type() === 'INTEGER') {
      return (
        this.distribution() === 'UNIFORM' ||
        this.distribution() === 'DISCRETE_UNIFORM'
      );
    }

    if (this.type() === 'DECIMAL') {
      return (
        this.distribution() === 'UNIFORM' ||
        this.distribution() === 'NORMAL'
      );
    }

    if (this.type() === 'CATEGORICAL') {
      return this.distribution() === 'CATEGORICAL';
    }

    return false;
  }

  get showRandomStringParameters(): boolean {
    return (
      this.type() === 'STRING' &&
      this.generator() === 'RANDOM_STRING'
    );
  }

  get showPatternParameters(): boolean {
    return (
      this.type() === 'STRING' &&
      this.generator() === 'PATTERN'
    );
  }

  get showSemanticParameters(): boolean {
    return (
      this.type() === 'STRING' &&
      this.generator() === 'SEMANTIC'
    );
  }

  canSave(): boolean {
    if (!this.name().trim()) {
      return false;
    }

    if (this.type() === 'IDENTIFIER') {
      return this.isStartingNumberValid();
    }

    if (this.type() === 'BOOLEAN') {
      return true;
    }

    if (this.type() === 'CATEGORICAL') {
      return this.isCategoricalConfigurationValid();
    }

    if (this.type() === 'STRING') {
      return this.isStringConfigurationValid();
    }

    if (this.type() === 'INTEGER' || this.type() === 'DECIMAL') {
      return this.isNumericConfigurationValid();
    }

    return false;
  }

  private isStringConfigurationValid(): boolean {
    if (!this.generator()) {
      return false;
    }

    if (this.generator() === 'PATTERN') {
      return this.pattern().trim().length > 0;
    }

    if (this.generator() === 'SEMANTIC') {
      return this.semanticDescription().trim().length > 0;
    }

    if (this.generator() === 'RANDOM_STRING') {
      const minimum = this.toInteger(this.minimumLength());
      const maximum = this.toInteger(this.maximumLength());

      if (minimum === undefined || maximum === undefined) {
        return false;
      }

      return (
        minimum >= 1 &&
        maximum >= minimum &&
        !!this.characterSet()
      );
    }

    return false;
  }

  private isNumericConfigurationValid(): boolean {
    if (!this.distribution()) {
      return false;
    }

    if (
      this.distribution() === 'UNIFORM' ||
      this.distribution() === 'DISCRETE_UNIFORM' ||
      this.distribution() === 'NORMAL'
    ) {
      if (this.type() === 'DECIMAL') {
        const comparison = compareExactDecimals(
          this.minimum(),
          this.maximum(),
        );

        return (
          comparison !== null &&
          comparison <= 0 &&
          this.decimalPrecisionScaleValidationMessage() === null
        );
      }

      const minimum = this.toNumber(this.minimum());
      const maximum = this.toNumber(this.maximum());

      if (minimum === undefined || maximum === undefined) {
        return false;
      }

      return minimum <= maximum;
    }

    return false;
  }

  private decimalPrecisionScaleValidationMessage(): string | null {
    const precisionText = this.precision().trim();
    const scaleText = this.scale().trim();

    if (!precisionText && !scaleText) {
      return null;
    }

    if (!precisionText || !scaleText) {
      return 'Enter both DECIMAL precision and scale, or leave both blank.';
    }

    if (!/^\d+$/.test(precisionText) || !/^\d+$/.test(scaleText)) {
      return 'Precision and scale must be whole numbers.';
    }

    const precision = Number(precisionText);
    const scale = Number(scaleText);

    if (
      !Number.isSafeInteger(precision) ||
      !Number.isSafeInteger(scale) ||
      precision < 1 ||
      scale < 0 ||
      scale > precision
    ) {
      return 'Precision must be positive. Scale must be between 0 and precision.';
    }

    for (const [label, value] of [
      ['Minimum', this.minimum()],
      ['Maximum', this.maximum()],
    ] as const) {
      const match = /^([+-]?)(?:(\d+)(?:\.(\d*))?|\.(\d+))$/.exec(
        value.trim(),
      );

      if (!match) {
        continue;
      }

      const integerPart = (match[2] ?? '0').replace(/^0+/, '');
      const fractionalPart = (match[3] ?? match[4] ?? '')
        .replace(/0+$/, '');

      if (fractionalPart.length > scale) {
        return `${label} cannot be represented at scale ${scale}.`;
      }

      if (integerPart.length > precision - scale) {
        return `${label} exceeds DECIMAL precision ${precision} and scale ${scale}.`;
      }
    }

    return null;
  }

  private isCategoricalConfigurationValid(): boolean {
    const values = this.parseValues();

    if (values.length === 0 || new Set(values).size !== values.length) {
      return false;
    }

    return (
      !this.categoricalCustomDistribution() ||
      this.isCategoricalDistributionValid()
    );
  }

  onCategoricalValuesChanged(value: string): void {
    const previousValues = this.parseValues();
    const nextValues = value
      .split(',')
      .map((item) => item.trim())
      .filter((item) => item.length > 0);

    this.categoricalValues.set(value);

    if (JSON.stringify(previousValues) !== JSON.stringify(nextValues)) {
      this.resetCategoricalDistribution();
    }
  }

  onCategoricalDistributionChange(
    change: CategoricalDistributionChange,
  ): void {
    this.categoricalCustomDistribution.set(change.mode === 'CUSTOM');
    this.categoricalWeights.set([...change.weights]);
  }

  resetCategoricalDistribution(): void {
    this.categoricalCustomDistribution.set(false);
    this.categoricalWeights.set([]);
  }

  get categoricalDistributionTotal(): number {
    return this.categoricalWeights().reduce(
      (total, weight) => total + weight,
      0,
    );
  }

  private isCategoricalDistributionValid(): boolean {
    const values = this.parseValues();
    const weights = this.categoricalWeights();

    return (
      weights.length === values.length &&
      weights.every(
        (weight) =>
          Number.isInteger(weight) && weight >= 0 && weight <= 100,
      ) &&
      weights.reduce((total, weight) => total + weight, 0) === 100
    );
  }

  private loadCategoricalWeights(
    rawWeights: unknown,
    valueCount: number,
  ): void {
    this.resetCategoricalDistribution();

    if (!Array.isArray(rawWeights) || rawWeights.length !== valueCount) {
      return;
    }

    const weights = rawWeights.map((weight) => Number(weight));

    if (
      weights.some(
        (weight) => !Number.isFinite(weight) || weight < 0,
      )
    ) {
      return;
    }

    const total = weights.reduce((sum, weight) => sum + weight, 0);

    if (total <= 0) {
      return;
    }

    const exactPercentages = weights.map(
      (weight) => (weight / total) * 100,
    );

    const normalized = exactPercentages.map(Math.floor);
    let remainder = 100 - normalized.reduce((sum, weight) => sum + weight, 0);

    const order = exactPercentages
      .map((value, index) => ({
        index,
        fraction: value - Math.floor(value),
      }))
      .sort((a, b) => b.fraction - a.fraction);

    for (let index = 0; index < remainder; index += 1) {
      normalized[order[index % order.length].index] += 1;
    }

    this.categoricalWeights.set(normalized);
    this.categoricalCustomDistribution.set(true);
  }

  get nameValidationMessage(): string {
    if (!this.showValidation() || this.name().trim()) {
      return '';
    }

    return 'Field name is required.';
  }

  get configurationValidationMessage(): string {
    if (!this.showValidation()) {
      return '';
    }

    if (this.type() === 'IDENTIFIER') {
      return this.isStartingNumberValid()
        ? ''
        : 'Starting number must be a positive whole number within the safe integer range.';
    }

    if (this.type() === 'STRING') {
      if (!this.generator()) {
        return 'Choose how FORGE should generate this text.';
      }

      if (this.generator() === 'PATTERN' && !this.pattern().trim()) {
        return 'Enter a pattern for the generated values.';
      }

      if (
        this.generator() === 'SEMANTIC' &&
        !this.semanticDescription().trim()
      ) {
        return 'Describe what this field represents.';
      }

      if (this.generator() === 'RANDOM_STRING') {
        const minimum = this.toInteger(this.minimumLength());
        const maximum = this.toInteger(this.maximumLength());

        if (minimum === undefined || maximum === undefined) {
          return 'Enter both minimum and maximum lengths.';
        }

        if (minimum < 1) {
          return 'Minimum length must be at least 1.';
        }

        if (maximum < minimum) {
          return 'Maximum length must be greater than or equal to minimum length.';
        }

        if (!this.characterSet()) {
          return 'Choose a character set.';
        }
      }
    }

    if (this.type() === 'INTEGER' || this.type() === 'DECIMAL') {
      if (!this.distribution()) {
        return 'Choose how values should be distributed.';
      }

      if (
        this.distribution() === 'UNIFORM' ||
        this.distribution() === 'DISCRETE_UNIFORM' ||
        this.distribution() === 'NORMAL'
      ) {
        if (this.type() === 'DECIMAL') {
          const comparison = compareExactDecimals(
            this.minimum(),
            this.maximum(),
          );

          if (comparison === null) {
            return 'Enter valid minimum and maximum decimal values.';
          }

          if (comparison > 0) {
            return 'Maximum must be greater than or equal to minimum.';
          }

          const precisionError =
            this.decimalPrecisionScaleValidationMessage();

          if (precisionError) {
            return precisionError;
          }
        } else {
          const minimum = this.toNumber(this.minimum());
          const maximum = this.toNumber(this.maximum());

          if (minimum === undefined || maximum === undefined) {
            return 'Enter both minimum and maximum values.';
          }

          if (minimum > maximum) {
            return 'Maximum must be greater than or equal to minimum.';
          }
        }
      }
    }

    if (this.type() === 'CATEGORICAL') {
      const values = this.parseValues();

      if (values.length === 0) {
        return 'Add at least one category value.';
      }

      if (new Set(values).size !== values.length) {
        return 'Category values must be unique.';
      }

      if (
        this.categoricalCustomDistribution() &&
        !this.isCategoricalDistributionValid()
      ) {
        return `Category percentages must total 100%. Current total: ${this.categoricalDistributionTotal}%.`;
      }
    }

    return '';
  }

  save(): void {
    this.showValidation.set(true);

    if (!this.canSave()) {
      return;
    }

    const existingField = this.field();
    const effectiveType = this.isEditMode && existingField
      ? existingField.type as FieldType
      : this.type();

    const draft: FieldDraft = {
      name: this.isEditMode && existingField
        ? existingField.name
        : this.name().trim(),
      type: effectiveType,
    };

    if (effectiveType === 'IDENTIFIER') {
      draft.identity = {
        strategy: 'SEQUENTIAL_ID',
        start: this.startingNumber(),
      };
    } else {
      draft.generation = this.buildGeneration();
    }

    this.saved.emit(draft);
  }

  requestDeleteConfirmation(): void {
    if (!this.deleteBusy() && this.field()) {
      this.deleteConfirmation.set(true);
    }
  }

  cancelDeleteConfirmation(): void {
    if (!this.deleteBusy()) {
      this.deleteConfirmation.set(false);
    }
  }

  confirmDelete(): void {
    if (!this.deleteBusy() && this.field()) {
      this.deleteRequested.emit();
    }
  }

  close(): void {
    this.closed.emit();
  }

  handleTypeChanged(value: FieldType): void {
    if (this.isEditMode) {
      return;
    }

    this.type.set(value);
    this.distribution.set('');
    this.generator.set('');
  }

  handleAiGenerate(prompt?: string, regenerate = false): void {
    const request = (prompt ?? this.aiPrompt()).trim();

    if (!request || this.aiGenerating()) {
      return;
    }

    this.aiPrompt.set(request);
    this.aiGenerating.set(true);
    this.aiProposal.set(null);
    this.aiProposalId.set(null);
    this.aiProposalMessage.set('');
    this.aiProposalStatus.set(null);
    this.aiProposalError.set('');

    this.aiService
      .proposeField({
        dataModelId: this.dataModelId(),
        regenerate,
        mode: this.isEditMode ? 'EDIT' : 'CREATE',
        entityName: this.entityName(),
        request,
        existingField: this.isEditMode && this.field()
          ? {
              name: this.field()!.name,
              type: this.field()!.type,
              identity: this.field()!.identity ?? null,
              generation: this.field()!.generation ?? null,
            }
          : null,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (response) => {
          this.aiProposalStatus.set(response.status);
          this.aiProposalMessage.set(response.message);
          this.aiProposalId.set(response.proposalId);
          this.aiProposal.set(response.proposal);
          this.aiGenerating.set(false);
        },
        error: (error) => {
          console.error(
            '[FORGE FieldDialog] Field AI proposal failed:',
            error,
          );

          this.aiProposal.set(null);
          this.aiProposalId.set(null);
          this.aiProposalStatus.set(null);
          this.aiProposalMessage.set('');
          this.aiProposalError.set(
            'FORGE AI could not generate a field proposal. You can continue by defining the field manually.',
          );
          this.aiGenerating.set(false);
        },
      });
  }

  regenerateAiProposal(): void {
    this.handleAiGenerate(undefined, true);
  }

  private recordProposalAccepted(proposalId: string): void {
    this.aiService.recordProposalActivity(
      this.dataModelId(),
      'field',
      'ACCEPTED',
      proposalId,
    ).subscribe({
      error: (error: unknown) => {
        console.warn('[FORGE] Unable to record AI proposal acceptance.', error);
      },
    });
  }

  useAiProposal(): void {
    if (this.isEditMode) {
      return;
    }

    const proposal = this.aiProposal();
    const proposalId = this.aiProposalId();

    if (!proposal || !proposalId) {
      return;
    }

    this.applyAiProposal(proposal);
    this.proposalAccepted.emit();
    this.recordProposalAccepted(proposalId);
  }

  private applyAiProposal(proposal: AIFieldProposal): void {
    this.showValidation.set(false);

    this.name.set(proposal.name);
    this.type.set(proposal.type);

    this.distribution.set('');
    this.generator.set('');
    this.minimum.set('');
    this.maximum.set('');
    this.pattern.set('');
    this.semanticDescription.set('');
    this.semanticMode.set('VOCABULARY');
    this.minimumLength.set('');
    this.maximumLength.set('');
    this.categoricalValues.set('');

    if (proposal.type === 'IDENTIFIER') {
      return;
    }

    const generation = proposal.generation;

    if (!generation) {
      return;
    }

    this.distribution.set(generation.distribution ?? '');
    this.generator.set(generation.generator ?? '');

    const parameters = generation.parameters ?? {};

    this.precision.set(
      parameters['precision'] !== undefined
        ? String(parameters['precision'])
        : '',
    );
    this.scale.set(
      parameters['scale'] !== undefined
        ? String(parameters['scale'])
        : '',
    );

    if (parameters['minimum'] !== undefined) {
      this.minimum.set(String(parameters['minimum']));
    }

    if (parameters['maximum'] !== undefined) {
      this.maximum.set(String(parameters['maximum']));
    }

    if (parameters['pattern'] !== undefined) {
      this.pattern.set(String(parameters['pattern']));
    }

    if (parameters['description'] !== undefined) {
      this.semanticDescription.set(String(parameters['description']));
    }
    this.semanticMode.set(
      parameters['mode'] === 'UNIQUE' ? 'UNIQUE' : 'VOCABULARY',
    );

    if (parameters['minimum_length'] !== undefined) {
      this.minimumLength.set(String(parameters['minimum_length']));
    }

    if (parameters['maximum_length'] !== undefined) {
      this.maximumLength.set(String(parameters['maximum_length']));
    }

    if (parameters['character_set'] !== undefined) {
      this.characterSet.set(
        String(parameters['character_set']) as
          | 'ALPHA'
          | 'DIGITS'
          | 'ALPHANUMERIC',
      );
    }

    if (Array.isArray(parameters['values'])) {
      const values = parameters['values'].map((value) => String(value));

      this.onCategoricalValuesChanged(values.join(', '));
      this.loadCategoricalWeights(parameters['weights'], values.length);
    }
  }

  private buildGeneration(): FieldDraft['generation'] {
    const generation: NonNullable<FieldDraft['generation']> = {
      strategy: 'RANDOM',
    };

    if (this.type() === 'BOOLEAN') {
      return generation;
    }

    if (this.type() === 'STRING') {
      const parameters: Record<string, unknown> = {};

      generation.generator = this.generator();

      if (this.generator() === 'RANDOM_STRING') {
        parameters['minimum_length'] = this.toInteger(
          this.minimumLength(),
        );
        parameters['maximum_length'] = this.toInteger(
          this.maximumLength(),
        );
        parameters['character_set'] = this.characterSet();
      }

      if (this.generator() === 'PATTERN') {
        parameters['pattern'] = this.pattern();
      }

      if (this.generator() === 'SEMANTIC') {
        parameters['description'] =
          this.semanticDescription().trim();
        parameters['mode'] = this.semanticMode();
      }

      if (Object.keys(parameters).length > 0) {
        generation.parameters = parameters;
      }

      return generation;
    }

    if (this.type() === 'CATEGORICAL') {
      generation.distribution = 'CATEGORICAL';
    } else {
      generation.distribution = this.distribution();
    }

    const parameters: Record<string, unknown> = {};

    if (
      this.distribution() === 'UNIFORM' ||
      this.distribution() === 'DISCRETE_UNIFORM' ||
      this.distribution() === 'NORMAL'
    ) {
      if (this.type() === 'DECIMAL') {
        parameters['minimum'] = this.minimum().trim();
        parameters['maximum'] = this.maximum().trim();

        if (this.precision().trim() && this.scale().trim()) {
          parameters['precision'] = Number(this.precision());
          parameters['scale'] = Number(this.scale());
        }
      } else {
        parameters['minimum'] = this.toNumber(this.minimum());
        parameters['maximum'] = this.toNumber(this.maximum());
      }
    }

    if (this.type() === 'CATEGORICAL') {
      parameters['values'] = this.parseValues();

      if (this.categoricalCustomDistribution()) {
        parameters['weights'] = [...this.categoricalWeights()];
      }
    }

    if (Object.keys(parameters).length > 0) {
      generation.parameters = parameters;
    }

    return generation;
  }

  previewPattern(pattern: string): string {
    const value = pattern.trim();

    if (!value) {
      return 'Enter a pattern above';
    }

    let seed = 0;

    for (let index = 0; index < value.length; index += 1) {
      seed = (seed * 31 + value.charCodeAt(index)) >>> 0;
    }

    const nextRandom = (): number => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };

    const uppercase = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    const lowercase = 'abcdefghijklmnopqrstuvwxyz';
    const digits = '0123456789';
    const alphanumeric = uppercase + lowercase + digits;

    return Array.from(value)
      .map((character) => {
        if (character === '#') {
          return digits[Math.floor(nextRandom() * digits.length)];
        }

        if (character === 'A') {
          return uppercase[Math.floor(nextRandom() * uppercase.length)];
        }

        if (character === 'a') {
          return lowercase[Math.floor(nextRandom() * lowercase.length)];
        }

        if (character === 'X') {
          return alphanumeric[
            Math.floor(nextRandom() * alphanumeric.length)
          ];
        }

        return character;
      })
      .join('');
  }

  private parseValues(): string[] {
    return this.categoricalValues()
      .split(',')
      .map((value) => value.trim())
      .filter(Boolean);
  }

  normalizeNumberInput(value: unknown): string {
    return value === null || value === undefined ? '' : String(value);
  }

  private toInteger(value: string): number | undefined {
    if (!value.trim()) {
      return undefined;
    }

    const parsed = Number.parseInt(value, 10);
    return Number.isFinite(parsed) ? parsed : undefined;
  }

  private toNumber(value: string): number | undefined {
    if (!value.trim()) {
      return undefined;
    }

    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : undefined;
  }

  isStartingNumberValid(): boolean {
    const value = this.startingNumber();
    return Number.isSafeInteger(value) && value >= 1;
  }

  private reset(): void {
    this.showValidation.set(false);
    this.name.set('');
    this.type.set('STRING');
    this.startingNumber.set(1);
    this.distribution.set('');
    this.generator.set('');
    this.minimum.set('');
    this.maximum.set('');
    this.precision.set('');
    this.scale.set('');
    this.pattern.set('');
    this.semanticDescription.set('');
    this.semanticMode.set('VOCABULARY');
    this.characterSet.set('ALPHANUMERIC');
    this.minimumLength.set('');
    this.maximumLength.set('');
    this.categoricalValues.set('');
    this.resetCategoricalDistribution();
  }

  private loadAiCapabilities(): void {
    this.aiCapabilityChecking.set(true);

    this.aiService
      .getCapabilities()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (capability) => {
          this.aiAvailable.set(capability.available);
          this.aiModel.set(capability.model);
          this.aiMode.set(capability.mode);
          this.aiCapabilityMessage.set(
            capability.available
              ? 'FORGE AI field authoring is available.'
              : capability.message,
          );
          this.aiCapabilityChecking.set(false);
        },
        error: () => {
          this.aiAvailable.set(false);
          this.aiCapabilityMessage.set(
            'FORGE AI is currently unavailable.',
          );
          this.aiCapabilityChecking.set(false);
        },
      });
  }
}
