import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, MONTH_NAMES, apiRequest, formatShortDate } from '../api/client';
import type { AnalysisRun } from '../api/types';
import { Alert, Button, Card, EmptyState, LoadingState, PageHeader } from '../components/ui/Primitives';
import { StatusBadge } from '../components/ui/Badges';

export function AnalysisPage() {
  const { activeWorkspace, targetYear } = useAuth();
  const [runs, setRuns] = useState<AnalysisRun[]>([]);
  const [selectedRun, setSelectedRun] = useState<AnalysisRun | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState<'deterministic' | 'ai' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadRuns = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    try {
      const list = await apiRequest<AnalysisRun[]>(
        `/api/v1/analytics/runs?workspace_id=${activeWorkspace.id}&year=${targetYear}`,
      );
      setRuns(list);
      if (list.length > 0) {
        const detail = await apiRequest<AnalysisRun>(`/api/v1/analytics/runs/${list[0].id}`);
        setSelectedRun(detail);
      } else {
        setSelectedRun(null);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load analysis runs.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace, targetYear]);

  useEffect(() => {
    void loadRuns();
  }, [loadRuns]);

  const triggerRun = async (includeAi: boolean) => {
    if (!activeWorkspace) return;
    setRunning(includeAi ? 'ai' : 'deterministic');
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<AnalysisRun>('/api/v1/analytics/run', {
        method: 'POST',
        body: {
          workspace_id: activeWorkspace.id,
          year: targetYear,
          include_ai: includeAi,
          force_refresh: true,
        },
      });
      setSelectedRun(res);
      setRuns((prev) => [res, ...prev.filter((r) => r.id !== res.id)]);
      if (includeAi && res.ai_status === 'failed') {
        setError(`Deterministic analytics completed, but AI interpretation failed: ${res.ai_error || 'Unavailable'}`);
      } else {
        setNotice(
          includeAi
            ? `Full AI + deterministic analysis completed using ${res.ai_model || 'configured model'}.`
            : 'Deterministic Python analytics run completed cleanly.',
        );
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Analysis failed.');
    } finally {
      setRunning(null);
    }
  };

  if (loading) return <LoadingState message="Loading analysis runs…" />;

  const payload = selectedRun?.analytics_payload;
  const summary = selectedRun?.summary_payload;

  const typeChartData = Object.entries(summary?.record_type_counts || {}).map(([name, count]) => ({
    name: name.replace(/_/g, ' '),
    count,
  }));

  return (
    <div>
      <PageHeader
        eyebrow={`Deterministic Engine · ${targetYear}`}
        title="Analysis"
        description="Python computes reproducible metrics first. Optional Gemini synthesis interprets verified facts without inventing data."
        actions={
          <>
            <Button
              variant="secondary"
              size="sm"
              loading={running === 'deterministic'}
              disabled={running !== null}
              onClick={() => triggerRun(false)}
            >
              <Play className="w-3.5 h-3.5" /> Run Deterministic
            </Button>
            <Button
              variant="navy"
              size="sm"
              loading={running === 'ai'}
              disabled={running !== null}
              onClick={() => triggerRun(true)}
            >
              <Sparkles className="w-3.5 h-3.5" /> Run with Gemini
            </Button>
          </>
        }
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}

      {!selectedRun ? (
        <EmptyState
          title={`No analysis runs for ${targetYear}`}
          description="Run deterministic Python analytics to calculate coverage, goals, expenses, anomalies, and postponed items."
          action={
            <Button onClick={() => triggerRun(false)} loading={running === 'deterministic'}>
              Run First Analysis
            </Button>
          }
        />
      ) : (
        <div className="space-y-8">
          {/* Active Run Metadata */}
          <Card className="p-5 bg-ivory-dark flex flex-wrap items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-3 text-xs">
              <StatusBadge status={selectedRun.status} />
              <span className="font-mono text-charcoal-soft">type: {selectedRun.run_type}</span>
              {selectedRun.ai_model && <span className="font-mono text-navy">model: {selectedRun.ai_model}</span>}
              {selectedRun.total_tokens > 0 && (
                <span className="font-mono text-ink-muted">{selectedRun.total_tokens} tokens</span>
              )}
              <span className="text-ink-muted">{formatShortDate(selectedRun.created_at)}</span>
            </div>
            <Link to="/insights" className="text-xs font-medium text-navy hover:underline">
              Explore generated insights →
            </Link>
          </Card>

          {/* AI Executive Summary if present */}
          {payload?.ai_executive_summary && (
            <Card className="p-6 border-l-4 border-l-terracotta">
              <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta mb-2">
                Gemini Synthesis · Interpretation
              </p>
              <p className="text-sm text-charcoal leading-relaxed mb-4">{payload.ai_executive_summary}</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-4 border-t border-stone-border text-xs">
                <div>
                  <p className="font-semibold text-charcoal mb-1.5">Potential Blind Spots</p>
                  {payload.ai_blind_spots && payload.ai_blind_spots.length > 0 ? (
                    <ul className="list-disc pl-4 space-y-1 text-charcoal-soft">
                      {payload.ai_blind_spots.map((b, i) => <li key={i}>{b}</li>)}
                    </ul>
                  ) : (
                    <p className="text-ink-muted">None highlighted.</p>
                  )}
                </div>
                <div>
                  <p className="font-semibold text-charcoal mb-1.5">Missing Information</p>
                  {payload.ai_missing_information && payload.ai_missing_information.length > 0 ? (
                    <ul className="list-disc pl-4 space-y-1 text-charcoal-soft">
                      {payload.ai_missing_information.map((m, i) => <li key={i}>{m}</li>)}
                    </ul>
                  ) : (
                    <p className="text-ink-muted">None highlighted.</p>
                  )}
                </div>
              </div>
            </Card>
          )}

          {/* Record Distribution + Postponed Goals */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-6 p-6">
              <h2 className="text-xl font-medium text-charcoal mb-4">Records by Type</h2>
              {typeChartData.length === 0 ? (
                <p className="text-sm text-charcoal-soft">No records recorded for {targetYear}.</p>
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={typeChartData} layout="vertical" margin={{ left: 16, right: 16 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#d9d0c1" horizontal={false} />
                      <XAxis type="number" allowDecimals={false} tick={{ fill: '#6f6a62', fontSize: 11 }} />
                      <YAxis type="category" dataKey="name" width={115} tick={{ fill: '#4a4640', fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#faf7f2',
                          borderColor: '#d9d0c1',
                          borderRadius: '2px',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="count" fill="#1b365d" radius={[0, 2, 2, 0]} maxBarSize={22} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>

            <Card className="lg:col-span-6 p-6">
              <h2 className="text-xl font-medium text-charcoal mb-4">Postponed Goals</h2>
              {!payload?.repeatedly_postponed_goals?.length ? (
                <p className="text-sm text-charcoal-soft">No postponed or deferred goals found in {targetYear} records.</p>
              ) : (
                <ul className="divide-y divide-stone-border">
                  {payload.repeatedly_postponed_goals.map((g) => (
                    <li key={g.title} className="py-3 first:pt-0 last:pb-0 flex items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-medium text-charcoal">{g.title}</p>
                        <p className="text-xs text-charcoal-soft mt-0.5">
                          Logged in {g.months.map((m) => MONTH_NAMES[m - 1]).join(', ')}
                        </p>
                      </div>
                      <span
                        className={`text-xs font-mono px-2 py-0.5 border rounded-sm shrink-0 ${
                          g.is_repeatedly_postponed
                            ? 'bg-terracotta-tint text-terracotta-dark border-terracotta/30'
                            : 'bg-ochre-tint text-ochre border-ochre/30'
                        }`}
                      >
                        {g.occurrences}x
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          {/* Anomalies & Missing Periods */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="p-6">
              <h2 className="text-xl font-medium text-charcoal mb-3">Volume Anomalies</h2>
              {!payload?.anomalies?.length ? (
                <p className="text-sm text-charcoal-soft">
                  No statistically notable monthly spikes or dips detected (requires ≥4 active months).
                </p>
              ) : (
                <ul className="space-y-2.5 text-sm">
                  {payload.anomalies.map((a) => (
                    <li key={a.month} className="p-3 bg-ivory-dark border border-stone-border rounded-sm">
                      <span className="font-medium text-charcoal capitalize">
                        {MONTH_NAMES[a.month - 1]} {targetYear} — {a.direction}
                      </span>
                      <span className="block text-xs text-charcoal-soft font-mono mt-0.5">
                        {a.total_records} records vs. mean {a.mean_active_month} (z = {a.z_score})
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card className="p-6">
              <h2 className="text-xl font-medium text-charcoal mb-3">Coverage & Missing Periods</h2>
              <p className="text-sm text-charcoal-soft mb-3">
                Months represented: <strong className="text-charcoal tabular-nums">{summary?.months_with_data_count || 0} / 12</strong>
                {' '}({Math.round((summary?.coverage_ratio || 0) * 100)}%).
              </p>
              {summary?.missing_months?.length ? (
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {summary.missing_months.map((m) => (
                    <span
                      key={m}
                      className="text-xs px-2 py-0.5 border border-dashed border-stone-muted bg-ivory-dark text-ink-muted rounded-sm"
                    >
                      {MONTH_NAMES[m - 1]}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-sage mb-2">All 12 months contain at least one record.</p>
              )}
              <p className="text-xs text-ink-muted leading-relaxed">
                Missing months mean no data was uploaded for those periods—never assumed to be inactivity or zero progress.
              </p>
            </Card>
          </div>

          {/* Historical Runs */}
          {runs.length > 1 && (
            <Card className="p-6">
              <h2 className="text-xl font-medium text-charcoal mb-3">Run History</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-stone-border text-[10px] uppercase tracking-[0.08em] text-ink-muted">
                      <th className="py-2 pr-4">Date</th>
                      <th className="py-2 pr-4">Type</th>
                      <th className="py-2 pr-4">Status</th>
                      <th className="py-2 pr-4">Model</th>
                      <th className="py-2 text-right">Select</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-border">
                    {runs.slice(0, 10).map((r) => (
                      <tr key={r.id}>
                        <td className="py-2 pr-4 font-mono">{formatShortDate(r.created_at)}</td>
                        <td className="py-2 pr-4">{r.run_type}</td>
                        <td className="py-2 pr-4"><StatusBadge status={r.status} /></td>
                        <td className="py-2 pr-4 font-mono text-ink-muted">{r.ai_model || '—'}</td>
                        <td className="py-2 text-right">
                          <Button
                            size="sm"
                            variant="ghost"
                            disabled={selectedRun.id === r.id}
                            onClick={async () => {
                              const full = await apiRequest<AnalysisRun>(`/api/v1/analytics/runs/${r.id}`);
                              setSelectedRun(full);
                            }}
                          >
                            {selectedRun.id === r.id ? 'Viewing' : 'Open'}
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
