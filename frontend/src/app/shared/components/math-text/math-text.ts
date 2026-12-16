// shared/components/math-text/math-text.ts
import { Component, ElementRef, Input, OnChanges, SimpleChanges, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import katex from 'katex';

@Component({
  selector: 'app-math-text',
  standalone: true,
  imports: [CommonModule],
  template: `<span #container class="math-content"></span>`,
  styles: [`
    .math-content {
      display: inline;
      line-height: 1.75;
      overflow-wrap: anywhere;
    }
    .math-content :where(.katex-display) {
      max-width: 100%;
      margin: var(--space-s) 0;
      padding: var(--space-s) 0.25em;
      overflow-x: auto;
      overflow-y: hidden;
      text-align: left;
      scrollbar-width: none;
    }
    .math-content :where(.katex-display)::-webkit-scrollbar { display: none; }
    .math-content :where(.katex-display > .katex) { line-height: 1.75; }
    .math-content :where(.katex) {
      font-size: 1.04em;
    }
  `],
})
export class MathTextComponent implements OnChanges {
  @Input() text = '';
  @ViewChild('container', { static: true }) container!: ElementRef<HTMLSpanElement>;

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['text']) {
      this.render();
    }
  }

  private render(): void {
    const el = this.container.nativeElement;
    const raw = this.text || '';

    if (!raw.trim()) {
      el.innerHTML = '';
      return;
    }

    try {
      el.innerHTML = this.parseAndRender(raw);
    } catch {
      el.textContent = raw;
    }
  }

  private parseAndRender(input: string): string {
    const hasDelimitedMath = /\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$/.test(input);
    if (!hasDelimitedMath && /\\(frac|sqrt|cdot|times|pm|le|ge|neq|overline)|\^{|_{/.test(input)) {
      return this.renderMath(input, false);
    }

    const segments: string[] = [];
    const delimiterPattern = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([^\n]+?)\\\)|(?<!\\)\$([^$\n]+?)\$/g;
    let cursor = 0;
    let match: RegExpExecArray | null;

    while ((match = delimiterPattern.exec(input)) !== null) {
      segments.push(this.escapeText(input.slice(cursor, match.index)));
      const display = match[1] !== undefined || match[2] !== undefined;
      const expression = match[1] ?? match[2] ?? match[3] ?? match[4] ?? '';
      segments.push(this.renderMath(expression, display));
      cursor = match.index + match[0].length;
    }

    segments.push(this.escapeText(input.slice(cursor)));
    return segments.join('');
  }

  private renderMath(expression: string, displayMode: boolean): string {
    try {
      return katex.renderToString(expression.trim(), {
        displayMode,
        throwOnError: false,
        output: 'htmlAndMathml',
        strict: 'warn',
        trust: false,
      });
    } catch {
      return this.escapeText(expression);
    }
  }

  private escapeText(value: string): string {
    return value
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;')
      .replace(/\\\$/g, '$')
      .replace(/\\,/g, '\u202f')
      .replace(/\\%/g, '%')
      .replace(/\n/g, '<br>');
  }
}
