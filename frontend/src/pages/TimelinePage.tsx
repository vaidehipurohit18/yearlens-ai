import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ApiError, FULL_MONTH_NAMES, apiRequest } from '../api/client';
import type { MonthlyMetric } from '../api/types';
import { Alert, Card, LoadingState, PageHeader } from '../components/ui/Primitives';
import { StatusBadge } from '../components/ui/Badges';

export function TimelinePage() {
  const { activeWorkspace, targetYear } = useAuth();
  const [months, setMonths] = useState<MonthlyMetric[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeWorkspace) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiRequest<MonthlyMetric[]>(`/api/v1/analytics/monthly?workspace_id=${activeWorkspace.id}&year=${targetYear}`)
      .then((res) => {
        if (!cancelled) setMonths(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : 'Unable to load monthly timeline.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeWorkspace, targetYear]);

  if (loading) return <LoadingState message="Loading 12-month timeline…" />;

  return (
    <div>
      <PageHeader
        eyebrow={`Monthly Breakdown · ${targetYear}`}
        title="Monthly Timeline"
        description="Distinguishes active months, incomplete records, confirmed inactivity, and missing data. Blank dashes never mean zero."
        actions={
          <Link to="/data-studio" className="text-xs font-medium text-navy hover:underline">
            Upload missing months →
          </Link>
        }
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}

      {months.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 mb-5 text-xs">
          {(['has_data', 'incomplete', 'confirmed_inactivity', 'no_data'] as const).map((st) => {
            const count = months.filter((m) => m.data_status === st).length;
            if (count === 0 && st === 'confirmed_inactivity') return null;
            return (
              <div key={st} className="inline-flex items-center gap-1.5">
                <StatusBadge status={st} />
                <span className="font-mono text-charcoal-soft tabular-nums">{count}</span>
              </div>
            );
          })}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {months.map((m) => {
          const isMissing = m.data_status === 'no_data';
          const currMap = m.metrics_json?.expense_by_currency || {};
          const currEntries = Object.entries(currMap);
          return (
            <Card
              key={m.id}
              className={`p-5 ${isMissing ? 'bg-ivory-dark/50 border-dashed border-stone-muted' : 'bg-ivory'}`}
            >
              <div className="flex items-start justify-between gap-2 pb-3 mb-3 border-b border-stone-border">
                <div>
                  <h2 className="text-xl font-medium text-charcoal">{FULL_MONTH_NAMES[m.month - 1]}</h2>
                  <p className="text-[11px] font-mono text-ink-muted">{m.year}-{String(m.month).padStart(2, '0')}</p>
                </div>
                <StatusBadge status={m.data_status} />
              </div>

              {isMissing ? (
                <p className="text-xs text-ink-muted leading-relaxed py-4">
                  No records available for this month. Absence of data is not interpreted as inactivity.
                </p>
              ) : (
                <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
                  <div>
                    <dt className="text-ink-muted">Total records</dt>
                    <dd className="font-mono font-medium text-charcoal tabular-nums">{m.total_records}</dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Journals</dt>
                    <dd className="font-mono text-charcoal tabular-nums">{m.journal_count}</dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Events</dt>
                    <dd className="font-mono text-charcoal tabular-nums">{m.calendar_event_count}</dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Achievements</dt>
                    <dd className="font-mono text-terracotta font-medium tabular-nums">{m.achievement_count}</dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Goals (Done / Def.)</dt>
                    <dd className="font-mono text-charcoal tabular-nums">
                      {m.goal_count} ({m.completed_goal_count} / {m.postponed_goal_count})
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Milestones</dt>
                    <dd className="font-mono text-charcoal tabular-nums">
                      {m.completed_milestone_count}/{m.project_milestone_count}
                    </dd>
                  </div>
                  <div className="col-span-2 pt-2 mt-1 border-t border-stone-border/70">
                    <dt className="text-ink-muted mb-0.5">Recorded Expenses</dt>
                    <dd className="font-mono text-charcoal tabular-nums">
                      {currEntries.length === 0
                        ? '— (no expense data)'
                        : currEntries.map(([c, v]) => `${c} ${v.toFixed(2)}`).join(' · ')}
                    </dd>
                  </div>
                </dl>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
