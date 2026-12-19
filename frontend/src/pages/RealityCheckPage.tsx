import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { RefreshCw, Scale } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest, formatShortDate } from '../api/client';
import type { Insight, InsightFeedback, Paginated } from '../api/types';
import {
  Alert,
  Button,
  Card,
  EmptyState,
  Label,
  LoadingState,
  PageHeader,
  Select,
  Textarea,
} from '../components/ui/Primitives';
import { EpistemicBadge, StatusBadge } from '../components/ui/Badges';

export function RealityCheckPage() {
  const { activeWorkspace } = useAuth();
  const [searchParams] = useSearchParams();
  const preselectedId = searchParams.get('insight') || '';

  const [insights, setInsights] = useState<Insight[]>([]);
  const [feedbackList, setFeedbackList] = useState<InsightFeedback[]>([]);
  const [selectedInsightId, setSelectedInsightId] = useState(preselectedId);
  const [challengeType, setChallengeType] = useState<InsightFeedback['challenge_type']>('missing_context');
  const [userContext, setUserContext] = useState('');
  const [reassessNow, setReassessNow] = useState(true);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    try {
      const [insRes, fbRes] = await Promise.all([
        apiRequest<Paginated<Insight>>(`/api/v1/insights?workspace_id=${activeWorkspace.id}&page=1&page_size=50`),
        apiRequest<InsightFeedback[]>(`/api/v1/feedback?workspace_id=${activeWorkspace.id}`),
      ]);
      setInsights(insRes.items);
      setFeedbackList(fbRes);
      setSelectedInsightId((prev) => {
        if (preselectedId && insRes.items.some((i) => i.id === preselectedId)) return preselectedId;
        if (prev && insRes.items.some((i) => i.id === prev)) return prev;
        return insRes.items[0]?.id || '';
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load Reality Check records.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace, preselectedId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleChallenge = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedInsightId || userContext.trim().length < 5) {
      setError('Select an insight and provide at least 5 characters of context.');
      return;
    }
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<InsightFeedback>(`/api/v1/feedback/insights/${selectedInsightId}/challenge`, {
        method: 'POST',
        body: {
          challenge_type: challengeType,
          user_context: userContext.trim(),
          reassess: reassessNow,
        },
      });
      setUserContext('');
      setFeedbackList((prev) => [res, ...prev]);
      if (res.status === 'ai_unavailable') {
        setError(`Challenge saved, but AI reassessment failed: ${res.ai_error || 'Unavailable'}`);
      } else if (res.status === 'reassessed') {
        setNotice('Reassessment completed. Original insight and source records remain untouched.');
      } else {
        setNotice('Challenge recorded. Trigger reassessment whenever ready.');
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not submit challenge.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRetryReassess = async (feedbackId: string) => {
    setRetryingId(feedbackId);
    setError(null);
    try {
      const updated = await apiRequest<InsightFeedback>(`/api/v1/feedback/${feedbackId}/reassess`, {
        method: 'POST',
      });
      setFeedbackList((prev) => prev.map((f) => (f.id === feedbackId ? updated : f)));
      if (updated.status === 'reassessed') {
        setNotice('Reassessment completed successfully.');
      } else {
        setError(updated.ai_error || 'AI reassessment unavailable.');
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Retry failed.');
    } finally {
      setRetryingId(null);
    }
  };

  const selectedInsight = insights.find((i) => i.id === selectedInsightId);

  return (
    <div>
      <PageHeader
        eyebrow="Epistemic Correction"
        title="Reality Check"
        description="Challenge any insight with personal context. Your context is stored separately as unverified input—original source data is never overwritten."
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}

      {loading ? (
        <LoadingState message="Loading insights and feedback history…" />
      ) : (
        <div className="space-y-8">
          <Card className="p-6 bg-ivory-dark">
            <h2 className="text-xl font-medium text-charcoal mb-4 flex items-center gap-2">
              <Scale className="w-5 h-5 text-terracotta" aria-hidden="true" />
              Submit a Challenge
            </h2>
            {insights.length === 0 ? (
              <p className="text-sm text-charcoal-soft">
                Generate insights first in <Link to="/insights" className="text-navy hover:underline">Insights</Link> before submitting a Reality Check challenge.
              </p>
            ) : (
              <form onSubmit={handleChallenge} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                  <div className="md:col-span-8">
                    <Label htmlFor="rc-insight">Insight to challenge</Label>
                    <Select
                      id="rc-insight"
                      value={selectedInsightId}
                      onChange={(e) => setSelectedInsightId(e.target.value)}
                    >
                      {insights.map((i) => (
                        <option key={i.id} value={i.id}>
                          [{i.classification}] {i.title}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div className="md:col-span-4">
                    <Label htmlFor="rc-type">Challenge type</Label>
                    <Select
                      id="rc-type"
                      value={challengeType}
                      onChange={(e) => setChallengeType(e.target.value as InsightFeedback['challenge_type'])}
                    >
                      <option value="missing_context">Missing context</option>
                      <option value="misinterpreted">Misinterpreted</option>
                      <option value="inaccurate">Inaccurate</option>
                      <option value="disagree">Disagree</option>
                    </Select>
                  </div>
                </div>

                {selectedInsight && (
                  <div className="p-4 bg-ivory border border-stone-border rounded-sm text-xs text-charcoal-soft">
                    <p className="font-semibold text-charcoal mb-1">Original finding:</p>
                    <p>{selectedInsight.description}</p>
                  </div>
                )}

                <div>
                  <Label htmlFor="rc-context">Additional context (recorded separately, never alters source data)</Label>
                  <Textarea
                    id="rc-context"
                    rows={3}
                    value={userContext}
                    onChange={(e) => setUserContext(e.target.value)}
                    placeholder="Explain what the uploaded records do not capture…"
                    required
                  />
                </div>

                <div className="flex flex-wrap items-center justify-between gap-4">
                  <label className="inline-flex items-center gap-2 text-xs text-charcoal-soft cursor-pointer">
                    <input
                      type="checkbox"
                      checked={reassessNow}
                      onChange={(e) => setReassessNow(e.target.checked)}
                      className="w-4 h-4 accent-navy"
                    />
                    Run Gemini reassessment immediately
                  </label>
                  <Button type="submit" loading={submitting} variant="navy">
                    Submit Challenge
                  </Button>
                </div>
              </form>
            )}
          </Card>

          <section>
            <h2 className="text-2xl font-medium text-charcoal mb-3">Challenge & Reassessment History</h2>
            {feedbackList.length === 0 ? (
              <EmptyState
                title="No challenges yet"
                description="Submitted challenges compare original vs. revised interpretations and track exactly which evidence changed or stayed unchanged."
              />
            ) : (
              <div className="space-y-4">
                {feedbackList.map((fb) => (
                  <Card key={fb.id} className="p-6">
                    <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-4 border-b border-stone-border">
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge status={fb.status} />
                        <span className="text-xs font-mono text-charcoal-soft">
                          {fb.challenge_type.replace(/_/g, ' ')}
                        </span>
                        <span className="text-xs text-ink-muted">· {formatShortDate(fb.created_at)}</span>
                      </div>
                      {fb.status !== 'reassessed' && (
                        <Button
                          size="sm"
                          variant="secondary"
                          loading={retryingId === fb.id}
                          onClick={() => void handleRetryReassess(fb.id)}
                        >
                          <RefreshCw className="w-3.5 h-3.5" /> Reassess
                        </Button>
                      )}
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
                      <div className="p-4 bg-ivory-dark border border-stone-border rounded-sm">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-muted">Original</span>
                          <EpistemicBadge classification={fb.original_classification} />
                        </div>
                        <p className="text-charcoal-soft leading-relaxed">{fb.original_interpretation}</p>
                      </div>
                      <div className="p-4 bg-ivory border border-navy/25 rounded-sm">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[10px] font-semibold uppercase tracking-[0.1em] text-navy">Revised</span>
                          <EpistemicBadge classification={fb.revised_classification} />
                        </div>
                        <p className="text-charcoal leading-relaxed">
                          {fb.revised_interpretation || fb.ai_error || 'Awaiting reassessment.'}
                        </p>
                      </div>
                    </div>

                    <div className="mt-4 pt-3 border-t border-stone-border text-xs space-y-1.5 text-charcoal-soft">
                      <p>
                        <strong className="text-charcoal">User context (unverified):</strong> {fb.user_context}
                      </p>
                      {fb.evidence_changes?.what_changed && (
                        <p><strong className="text-charcoal">What changed:</strong> {fb.evidence_changes.what_changed}</p>
                      )}
                      {fb.evidence_changes?.what_remained_unchanged && (
                        <p><strong className="text-charcoal">Remained unchanged:</strong> {fb.evidence_changes.what_remained_unchanged}</p>
                      )}
                      {fb.revised_insight_id && (
                        <Link to={`/insights/${fb.revised_insight_id}`} className="inline-block text-navy font-medium hover:underline pt-1">
                          Open revised insight record →
                        </Link>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
