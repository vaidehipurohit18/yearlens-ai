import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowRight, BarChart3, FolderUp, Lightbulb, MessageSquareQuote } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, MONTH_NAMES, apiRequest } from '../api/client';
import type { AnalyticsPayload, AnalyticsSummaryPayload, Insight, MonthlyMetric, Paginated } from '../api/types';
import { Alert, Button, Card, EmptyState, LoadingState, PageHeader } from '../components/ui/Primitives';
import { ConfidenceBadge, EpistemicBadge } from '../components/ui/Badges';

interface SummaryResp {
  analysis_run_id: string;
  status: string;
  ai_status: string | null;
  ai_error: string | null;
  summary: AnalyticsSummaryPayload;
  analytics: AnalyticsPayload;
}

export function DashboardPage() {
  const { activeWorkspace, targetYear } = useAuth();
  const [summary, setSummary] = useState<SummaryResp | null>(null);
  const [monthly, setMonthly] = useState<MonthlyMetric[]>([]);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeWorkspace) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      apiRequest<SummaryResp>(`/api/v1/analytics/summary?workspace_id=${activeWorkspace.id}&year=${targetYear}`),
      apiRequest<MonthlyMetric[]>(`/api/v1/analytics/monthly?workspace_id=${activeWorkspace.id}&year=${targetYear}`),
      apiRequest<Paginated<Insight>>(`/api/v1/insights?workspace_id=${activeWorkspace.id}&page=1&page_size=5`),
    ])
      .then(([s, m, ins]) => {
        if (cancelled) return;
        setSummary(s);
        setMonthly(m);
        setInsights(ins.items);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : 'Unable to load dashboard overview.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [activeWorkspace, targetYear]);

  if (loading) return <LoadingState message="Loading annual overview…" />;

  const s = summary?.summary;
  const hasRecords = (s?.total_records || 0) > 0;

  const chartData = monthly.map((m) => ({
    label: MONTH_NAMES[m.month - 1],
    records: m.total_records,
    status: m.data_status,
  }));

  return (
    <div>
      <PageHeader
        eyebrow={`${activeWorkspace?.name || 'Workspace'} · ${targetYear}`}
        title="Annual Review Overview"
        description="Deterministic counts computed from stored records, paired with verified evidence-linked findings."
        actions={
          <>
            <Link to="/data-studio">
              <Button variant="secondary" size="sm">
                <FolderUp className="w-3.5 h-3.5" /> Upload Data
              </Button>
            </Link>
            <Link to="/analysis">
              <Button variant="navy" size="sm">
                <BarChart3 className="w-3.5 h-3.5" /> Run Analysis
              </Button>
            </Link>
          </>
        }
      />

      {error && (
        <Alert variant="error" className="mb-6">
          {error}
        </Alert>
      )}

      {!hasRecords ? (
        <EmptyState
          icon={<FolderUp className="w-5 h-5" />}
          title={`No dated records for ${targetYear}`}
          description="Upload journals, calendars, spreadsheets, or reflections in Data Studio—or seed the synthetic demonstration dataset in Settings to explore every workflow."
          action={
            <div className="flex flex-wrap items-center justify-center gap-3">
              <Link to="/data-studio">
                <Button>Upload your first file</Button>
              </Link>
              <Link to="/settings">
                <Button variant="secondary">Load synthetic demo</Button>
              </Link>
            </div>
          }
        />
      ) : (
        <div className="space-y-8">
          {/* KPI Strip */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <Card className="p-5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-muted">Dated Records</p>
              <p className="font-editorial text-4xl text-charcoal mt-1 tabular-nums">{s!.total_records}</p>
              <p className="text-xs text-charcoal-soft mt-1">
                From {s!.distinct_source_count} source{s!.distinct_source_count === 1 ? '' : 's'}
                {s!.undated_record_count > 0 ? ` · ${s!.undated_record_count} undated` : ''}
              </p>
            </Card>
            <Card className="p-5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-muted">Data Coverage</p>
              <p className="font-editorial text-4xl text-navy mt-1 tabular-nums">
                {s!.months_with_data_count}
                <span className="text-xl text-ink-muted">/12</span>
              </p>
              <p className="text-xs text-charcoal-soft mt-1">
                {s!.missing_months.length > 0
                  ? `${s!.missing_months.length} month(s) with no data`
                  : 'All 12 months represented'}
              </p>
            </Card>
            <Card className="p-5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-muted">Goals Completed</p>
              <p className="font-editorial text-4xl text-charcoal mt-1 tabular-nums">
                {s!.goal_summary.completed}
                <span className="text-xl text-ink-muted">/{s!.goal_summary.total}</span>
              </p>
              <p className="text-xs text-charcoal-soft mt-1">
                {s!.goal_summary.postponed > 0
                  ? `${s!.goal_summary.postponed} postponed/deferred`
                  : 'No postponed goals logged'}
              </p>
            </Card>
            <Card className="p-5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-muted">Achievements</p>
              <p className="font-editorial text-4xl text-terracotta mt-1 tabular-nums">{s!.achievement_count}</p>
              <p className="text-xs text-charcoal-soft mt-1">
                {s!.milestone_summary.completed}/{s!.milestone_summary.total} milestones completed
              </p>
            </Card>
          </div>

          {/* Monthly Activity Chart + Expense Summary */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-8 p-6">
              <div className="flex items-start justify-between gap-4 mb-5">
                <div>
                  <h2 className="text-xl font-medium text-charcoal">Monthly Record Volume</h2>
                  <p className="text-xs text-charcoal-soft mt-0.5">
                    Missing months are shown as empty gaps—never treated as confirmed inactivity.
                  </p>
                </div>
                <Link to="/timeline" className="text-xs font-medium text-navy hover:underline inline-flex items-center gap-1 shrink-0">
                  Full timeline <ArrowRight className="w-3 h-3" />
                </Link>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#d9d0c1" vertical={false} />
                    <XAxis dataKey="label" tick={{ fill: '#6f6a62', fontSize: 11 }} axisLine={{ stroke: '#d9d0c1' }} tickLine={false} />
                    <YAxis allowDecimals={false} tick={{ fill: '#6f6a62', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#faf7f2',
                        borderColor: '#d9d0c1',
                        borderRadius: '2px',
                        fontSize: '12px',
                        color: '#1f1d1a',
                      }}
                      formatter={(val: number, _name, item) => [
                        item?.payload?.status === 'no_data' ? 'No data available' : `${val} record(s)`,
                        'Volume',
                      ]}
                    />
                    <Bar dataKey="records" radius={[2, 2, 0, 0]} maxBarSize={36}>
                      {chartData.map((entry, idx) => (
                        <Cell
                          key={idx}
                          fill={entry.status === 'incomplete' ? '#8c6223' : '#1b365d'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="flex flex-wrap items-center gap-4 mt-3 pt-3 border-t border-stone-border/70 text-[11px] text-ink-muted">
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 bg-navy rounded-[1px]" aria-hidden="true" /> Has data
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 bg-ochre rounded-[1px]" aria-hidden="true" /> Incomplete records
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 border border-dashed border-stone-muted rounded-[1px]" aria-hidden="true" /> Empty slot = no data (not zero)
                </span>
              </div>
            </Card>

            <Card className="lg:col-span-4 p-6 flex flex-col justify-between bg-ivory-dark">
              <div>
                <h2 className="text-xl font-medium text-charcoal mb-4">Expense Summary</h2>
                {s!.expense_summary.records_with_valid_amount === 0 ? (
                  <p className="text-sm text-charcoal-soft leading-relaxed">
                    No valid numeric expense entries recorded for {targetYear}.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {Object.entries(s!.expense_summary.totals_by_currency).map(([curr, amt]) => (
                      <div key={curr} className="pb-3 border-b border-stone-border">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.08em] text-ink-muted">{curr}</p>
                        <p className="font-editorial text-3xl text-charcoal tabular-nums">
                          {amt.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                        </p>
                      </div>
                    ))}
                    <p className="text-xs text-charcoal-soft">
                      {s!.expense_summary.records_with_valid_amount} valid entry/entries
                      {s!.expense_summary.missing_amount_count > 0
                        ? ` · ${s!.expense_summary.missing_amount_count} missing amount(s) excluded (not coerced to 0)`
                        : ''}
                    </p>
                  </div>
                )}
              </div>

              <div className="pt-5 mt-5 border-t border-stone-border space-y-2">
                <Link to="/ask" className="w-full inline-flex items-center justify-between px-3 py-2 text-xs font-medium bg-ivory border border-stone-border hover:bg-stone-surface rounded-sm transition-colors">
                  <span className="inline-flex items-center gap-2"><MessageSquareQuote className="w-3.5 h-3.5 text-terracotta" /> Ask Your Year</span>
                  <ArrowRight className="w-3.5 h-3.5 text-ink-muted" />
                </Link>
                <Link to="/reports" className="w-full inline-flex items-center justify-between px-3 py-2 text-xs font-medium bg-ivory border border-stone-border hover:bg-stone-surface rounded-sm transition-colors">
                  <span>Export Annual PDF Report</span>
                  <ArrowRight className="w-3.5 h-3.5 text-ink-muted" />
                </Link>
              </div>
            </Card>
          </div>

          {/* Recent Evidence-Linked Insights */}
          <section>
            <div className="flex items-end justify-between mb-4">
              <div>
                <h2 className="text-2xl font-medium text-charcoal">Recent Findings</h2>
                <p className="text-xs text-charcoal-soft mt-0.5">Select any finding to inspect supporting evidence and confidence rationale.</p>
              </div>
              <Link to="/insights" className="text-xs font-medium text-navy hover:underline inline-flex items-center gap-1">
                View all insights <ArrowRight className="w-3 h-3" />
              </Link>
            </div>
            {insights.length === 0 ? (
              <Card className="p-6 text-sm text-charcoal-soft">
                No insights persisted yet. Run analysis to generate deterministic facts and Gemini interpretations.
              </Card>
            ) : (
              <div className="divide-y divide-stone-border border border-stone-border bg-ivory rounded-sm">
                {insights.map((ins) => (
                  <Link
                    key={ins.id}
                    to={`/insights/${ins.id}`}
                    className="block p-5 hover:bg-ivory-dark/70 transition-colors"
                  >
                    <div className="flex flex-wrap items-center gap-2 mb-2">
                      <EpistemicBadge classification={ins.classification} />
                      <ConfidenceBadge level={ins.confidence_level} score={ins.confidence_score} />
                      <span className="text-[11px] font-mono text-ink-muted">
                        {ins.evidence_count} evidence link{ins.evidence_count === 1 ? '' : 's'}
                      </span>
                    </div>
                    <h3 className="text-lg font-medium text-charcoal">{ins.title}</h3>
                    <p className="text-sm text-charcoal-soft mt-1 line-clamp-2">{ins.description}</p>
                  </Link>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {summary?.ai_status === 'failed' && summary.ai_error && (
        <Alert variant="warning" title="AI Interpretation Unavailable" className="mt-6">
          {summary.ai_error} Deterministic metrics remain fully available.
        </Alert>
      )}
      {insights.length > 0 && (
        <div className="mt-6 flex items-center gap-2 text-xs text-ink-muted">
          <Lightbulb className="w-3.5 h-3.5" aria-hidden="true" />
          <span>Tip: Challenge any interpretation in Reality Check without altering your original source records.</span>
        </div>
      )}
    </div>
  );
}
