import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest } from '../api/client';
import type { EpistemicClassification, GenerateInsightsResponse, Insight, Paginated } from '../api/types';
import { Alert, Button, Card, EmptyState, LoadingState, PageHeader, Pagination, Select } from '../components/ui/Primitives';
import { ConfidenceBadge, EpistemicBadge } from '../components/ui/Badges';

const FILTER_OPTIONS: { value: '' | EpistemicClassification; label: string }[] = [
  { value: '', label: 'All classifications' },
  { value: 'FACT', label: 'Fact' },
  { value: 'INTERPRETATION', label: 'Interpretation' },
  { value: 'HYPOTHESIS', label: 'Hypothesis' },
  { value: 'INSUFFICIENT_EVIDENCE', label: 'Insufficient Evidence' },
];

export function InsightsPage() {
  const { activeWorkspace, targetYear } = useAuth();
  const [data, setData] = useState<Paginated<Insight> | null>(null);
  const [classification, setClassification] = useState<'' | EpistemicClassification>('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadInsights = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      workspace_id: activeWorkspace.id,
      page: String(page),
      page_size: '12',
    });
    if (classification) params.set('classification', classification);
    try {
      const res = await apiRequest<Paginated<Insight>>(`/api/v1/insights?${params.toString()}`);
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load insights.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace, classification, page]);

  useEffect(() => {
    void loadInsights();
  }, [loadInsights]);

  const handleGenerate = async () => {
    if (!activeWorkspace) return;
    setGenerating(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<GenerateInsightsResponse>('/api/v1/insights/generate', {
        method: 'POST',
        body: {
          workspace_id: activeWorkspace.id,
          year: targetYear,
          include_ai: true,
          force_refresh: true,
        },
      });
      if (res.ai_status === 'failed') {
        setError(`Deterministic facts persisted, but Gemini could not complete synthesis: ${res.ai_error || 'Unavailable'}`);
      } else {
        setNotice(`Generated ${res.insight_count} finding(s) via ${res.ai_model || 'analytics engine'}.`);
      }
      setPage(1);
      await loadInsights();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to generate insights.');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Evidence Explorer"
        title="Insights"
        description="Every finding is classified explicitly and scored deterministically from sample size, coverage, source diversity, and record completeness."
        actions={
          <>
            <div className="w-48">
              <Select
                aria-label="Filter by classification"
                value={classification}
                onChange={(e) => {
                  setClassification(e.target.value as '' | EpistemicClassification);
                  setPage(1);
                }}
              >
                {FILTER_OPTIONS.map((opt) => (
                  <option key={opt.value || 'all'} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </Select>
            </div>
            <Button variant="navy" size="sm" loading={generating} onClick={handleGenerate}>
              <Sparkles className="w-3.5 h-3.5" /> Generate Insights
            </Button>
          </>
        }
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}

      {loading ? (
        <LoadingState message="Loading insights…" />
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          title="No insights found"
          description="Generate insights for the selected year or adjust your classification filter."
          action={
            <Button onClick={handleGenerate} loading={generating}>
              Generate Insights for {targetYear}
            </Button>
          }
        />
      ) : (
        <div className="space-y-4">
          {data.items.map((ins) => (
            <Card key={ins.id} className="p-6 hover:border-navy/40 transition-colors">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                <div className="flex flex-wrap items-center gap-2">
                  <EpistemicBadge classification={ins.classification} />
                  <ConfidenceBadge level={ins.confidence_level} score={ins.confidence_score} />
                  {ins.generated_by === 'reality_check' && (
                    <span className="text-[10px] font-semibold uppercase tracking-[0.06em] px-2 py-0.5 border border-navy/25 bg-navy-tint text-navy rounded-sm">
                      Revised
                    </span>
                  )}
                  {ins.is_private && (
                    <span className="text-[10px] font-semibold uppercase tracking-[0.06em] px-2 py-0.5 border border-terracotta/30 bg-terracotta-tint text-terracotta-dark rounded-sm">
                      Private
                    </span>
                  )}
                </div>
                <span className="text-xs font-mono text-ink-muted">{ins.period_label || targetYear}</span>
              </div>
              <h2 className="text-xl font-medium text-charcoal mb-1.5">{ins.title}</h2>
              <p className="text-sm text-charcoal-soft leading-relaxed mb-4">{ins.description}</p>
              <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-stone-border text-xs">
                <span className="font-mono text-ink-muted">
                  {ins.evidence_count} verified evidence link{ins.evidence_count === 1 ? '' : 's'} · source: {ins.generated_by}
                </span>
                <Link
                  to={`/insights/${ins.id}`}
                  className="inline-flex items-center gap-1 font-medium text-navy hover:underline"
                >
                  Inspect evidence & rationale <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </Card>
          ))}
          <Pagination page={page} pageSize={12} total={data.total} onPageChange={setPage} />
        </div>
      )}
    </div>
  );
}
