import type { EpistemicClassification } from '../../api/types';

export function EpistemicBadge({ classification }: { classification: EpistemicClassification | null | undefined }) {
  if (!classification) return null;
  const styles: Record<EpistemicClassification, { cls: string; label: string }> = {
    FACT: {
      cls: 'bg-navy-tint text-navy border-navy/25',
      label: 'Fact',
    },
    INTERPRETATION: {
      cls: 'bg-terracotta-tint text-terracotta-dark border-terracotta/25',
      label: 'Interpretation',
    },
    HYPOTHESIS: {
      cls: 'bg-ochre-tint text-ochre border-ochre/25',
      label: 'Hypothesis',
    },
    INSUFFICIENT_EVIDENCE: {
      cls: 'bg-stone-surface text-charcoal-soft border-stone-border',
      label: 'Insufficient Evidence',
    },
  };
  const cfg = styles[classification] || styles.INSUFFICIENT_EVIDENCE;
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.06em] border rounded-sm ${cfg.cls}`}
    >
      {cfg.label}
    </span>
  );
}

export function ConfidenceBadge({
  level,
  score,
}: {
  level: 'high' | 'medium' | 'low' | 'insufficient';
  score?: number;
}) {
  const map = {
    high: 'text-sage bg-sage-tint border-sage/25',
    medium: 'text-navy bg-navy-tint border-navy/20',
    low: 'text-ochre bg-ochre-tint border-ochre/25',
    insufficient: 'text-ink-muted bg-stone-surface border-stone-border',
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-[11px] font-medium border rounded-sm tabular-nums ${map[level]}`}
      title="Deterministically calculated from sample size, coverage, source diversity, and extraction quality"
    >
      <span className="capitalize">{level} confidence</span>
      {score !== undefined && <span className="font-mono text-[10px]">({Math.round(score * 100)}%)</span>}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const s = (status || '').toLowerCase();
  let cls = 'bg-stone-surface text-charcoal-soft border-stone-border';
  if (['completed', 'has_data', 'reassessed', 'generated', 'valid'].includes(s)) {
    cls = 'bg-sage-tint text-sage border-sage/25';
  } else if (['partial', 'incomplete', 'processing', 'submitted', 'pending'].includes(s)) {
    cls = 'bg-ochre-tint text-ochre border-ochre/25';
  } else if (['failed', 'ai_unavailable'].includes(s)) {
    cls = 'bg-terracotta-tint text-terracotta-dark border-terracotta/25';
  } else if (s === 'no_data') {
    cls = 'bg-ivory-dark text-ink-muted border-stone-border border-dashed';
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-[11px] font-medium border rounded-sm ${cls}`}>
      {status.replace(/_/g, ' ')}
    </span>
  );
}

export function SyntheticBanner({ compact = false }: { compact?: boolean }) {
  return (
    <div
      role="status"
      className={`border border-ochre/30 bg-ochre-tint text-ochre rounded-sm flex items-center gap-2 ${
        compact ? 'px-2.5 py-1 text-xs' : 'px-4 py-2.5 text-sm'
      }`}
    >
      <span className="font-semibold uppercase tracking-[0.06em] text-[10px] px-1.5 py-0.5 border border-ochre/30 rounded-sm bg-ivory/70">
        Synthetic Demo
      </span>
      <span>
        {compact
          ? 'Demonstration dataset — not personal records.'
          : 'This workspace uses synthetic demonstration records processed through the real extraction, analytics, and evidence pipeline. It never represents real personal information.'}
      </span>
    </div>
  );
}
