import { Component, ElementRef, EventEmitter, Input, OnChanges, Output, SimpleChanges, ViewChild } from '@angular/core';

/** Diálogo de confirmación modal (elemento <dialog> nativo: foco atrapado y Escape incluidos). */
@Component({
  selector: 'app-confirm-dialog',
  standalone: true,
  template: `
    <dialog #dialog class="confirm-dialog" aria-labelledby="confirm-dialog-title" (cancel)="cancel.emit()" (close)="onNativeClose()">
      <div class="dialog-content">
        <h2 id="confirm-dialog-title">{{ title }}</h2>
        <p>{{ description }}</p>
        <div class="dialog-actions">
          <button type="button" class="btn btn-secondary" (click)="cancel.emit()">{{ cancelLabel }}</button>
          <button type="button" class="btn" [class.btn-danger]="variant === 'danger'" [class.btn-primary]="variant === 'primary'" (click)="confirm.emit()">{{ confirmLabel }}</button>
        </div>
      </div>
    </dialog>
  `,
  styles: [`
    .confirm-dialog { width: min(calc(100% - 2rem), 32rem); padding: 0; border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); color: var(--color-ink); box-shadow: var(--shadow-md); }
    .confirm-dialog::backdrop { background: var(--color-overlay); backdrop-filter: blur(2px); }
    .dialog-content { display: grid; gap: var(--space-xs); padding: var(--space-l); }
    h2, p { margin: 0; }
    h2 { font-size: var(--step-1); }
    p { color: var(--color-ink-muted); }
    .dialog-actions { display: flex; justify-content: flex-end; gap: var(--space-xs); margin-top: var(--space-xs); }
    @media (max-width: 30rem) { .dialog-actions { flex-direction: column-reverse; } .btn { width: 100%; } }
  `],
})
export class ConfirmDialogComponent implements OnChanges {
  @ViewChild('dialog', { static: true }) dialog!: ElementRef<HTMLDialogElement>;
  @Input() open = false;
  @Input() title = '';
  @Input() description = '';
  @Input() confirmLabel = 'Confirmar';
  @Input() cancelLabel = 'Cancelar';
  @Input() variant: 'danger' | 'primary' = 'danger';
  @Output() confirm = new EventEmitter<void>();
  @Output() cancel = new EventEmitter<void>();

  ngOnChanges(changes: SimpleChanges): void {
    if (!changes['open']) return;
    requestAnimationFrame(() => {
      const element = this.dialog.nativeElement;
      if (this.open && !element.open) element.showModal();
      if (!this.open && element.open) element.close();
    });
  }

  onNativeClose(): void {
    if (this.open) this.cancel.emit();
  }
}
