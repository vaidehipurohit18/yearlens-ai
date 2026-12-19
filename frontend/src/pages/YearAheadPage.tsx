import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Compass, Save, Sparkles, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, MONTH_NAMES, apiRequest } from '../api/client';
import type { ActionPlan } from '../api/types';
import {
  Alert,
  Button,
  Card,
  EmptyState,
  Input,
  Label,
  LoadingState,
  PageHeader,
  Textarea,
} from '../components/ui/Primitives';

export function YearAheadPage() {
  const { activeWorkspace, targetYear } = useAuth();
  const planYear = targetYear + 1;

  const [plans, setPlans] = useState<ActionPlan[]>([]);
  const [selected, setSelected] = useState<ActionPlan | null>(null);
  const [focusNotes, setFocusNotes] = useState('');
  const [editTitle, setEditTitle] = useState('');
  const [editSummary, setEditSummary] = useState('');

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadPlans = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    try {
      const list = await apiRequest<ActionPlan[]>(`/api/v1/plans?workspace_id=${activeWorkspace.id}`);
      setPlans(list);
      if (list.length > 0) {
        setSelected(list[0]);
        setEditTitle(list[0].title);
        setEditSummary(list[0].summary);
      } else {
        setSelected(null);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load action plans.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace]);

  useEffect(() => {
    void loadPlans();
  }, [loadPlans]);

  const handleGenerate = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace) return;
    setGenerating(true);
    setError(null);
    setNotice(null);
    try {
      const created = await apiRequest<ActionPlan>('/api/v1/plans/generate', {
        method: 'POST',
        body: {
          workspace_id: activeWorkspace.id,
          source_year: targetYear,
          target_year: planYear,
          focus_notes: focusNotes.trim(),
        },
      });
      setPlans((prev) => [created, ...prev]);
      setSelected(created);
      setEditTitle(created.title);
      setEditSummary(created.summary);
      setFocusNotes('');
      setNotice(`Generated ${planYear} plan grounded in your ${targetYear} insights.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not generate plan.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSave = async () => {
    if (!selected) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await apiRequest<ActionPlan>(`/api/v1/plans/${selected.id}`, {
        method: 'PATCH',
        body: { title: editTitle.trim(), summary: editSummary.trim() },
      });
      setPlans((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      setSelected(updated);
      setNotice('Plan changes saved.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save plan updates.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Delete this action plan?')) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/plans/${id}`, { method: 'DELETE' });
      const remaining = plans.filter((p) => p.id !== id);
      setPlans(remaining);
      setSelected(remaining[0] || null);
      if (remaining[0]) {
        setEditTitle(remaining[0].title);
        setEditSummary(remaining[0].summary);
      }
      setNotice('Plan deleted.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete plan.');
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow={`Forward Planning · ${targetYear} → ${planYear}`}
        title="Year Ahead"
        description="Generate a realistic next-year plan anchored in your actual insights—no generic motivational filler."
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}

      <Card className="p-6 mb-8 bg-ivory-dark">
        <form onSubmit={handleGenerate} className="space-y-4">
          <Label htmlFor="plan-notes">Optional focus notes for {planYear}</Label>
          <div className="flex flex-col sm:flex-row gap-3">
            <Input
              id="plan-notes"
              value={focusNotes}
              onChange={(e) => setFocusNotes(e.target.value)}
              placeholder="e.g. Fewer active goals, protect weekly review time"
            />
            <Button type="submit" variant="navy" loading={generating} className="shrink-0">
              <Sparkles className="w-3.5 h-3.5" /> Generate {planYear} Plan
            </Button>
          </div>
        </form>
      </Card>

      {loading ? (
        <LoadingState message="Loading action plans…" />
      ) : !selected ? (
        <EmptyState
          icon={<Compass className="w-5 h-5" />}
          title="No plans saved yet"
          description="Generate an evidence-grounded plan referencing your completed analysis and insights."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <Card className="lg:col-span-3 p-4 bg-ivory-dark h-fit">
            <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-muted mb-2">
              Saved Plans ({plans.length})
            </p>
            <ul className="space-y-1">
              {plans.map((p) => (
                <li key={p.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setSelected(p);
                      setEditTitle(p.title);
                      setEditSummary(p.summary);
                    }}
                    className={`w-full text-left px-3 py-2 text-xs rounded-sm border cursor-pointer ${
                      selected.id === p.id
                        ? 'bg-ivory border-terracotta text-charcoal font-medium'
                        : 'border-transparent hover:bg-stone-surface/60 text-charcoal-soft'
                    }`}
                  >
                    <p className="truncate">{p.title}</p>
                    <p className="font-mono text-[10px] text-ink-muted">{p.source_year} → {p.target_year}</p>
                  </button>
                </li>
              ))}
            </ul>
          </Card>

          <div className="lg:col-span-9 space-y-6">
            <Card className="p-6 space-y-4">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 space-y-3">
                  <div>
                    <Label htmlFor="edit-plan-title">Plan Title</Label>
                    <Input id="edit-plan-title" value={editTitle} onChange={(e) => setEditTitle(e.target.value)} />
                  </div>
                  <div>
                    <Label htmlFor="edit-plan-summary">Executive Summary</Label>
                    <Textarea id="edit-plan-summary" rows={3} value={editSummary} onChange={(e) => setEditSummary(e.target.value)} />
                  </div>
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-stone-border">
                <span className="text-[11px] font-mono text-ink-muted">
                  model: {selected.ai_model || selected.generated_by} · {selected.referenced_insight_ids.length} linked insight(s)
                </span>
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to="/reports"
                    className="text-xs font-medium text-navy hover:underline mr-2"
                  >
                    Export PDF with this plan →
                  </Link>
                  <Button size="sm" variant="danger" onClick={() => void handleDelete(selected.id)}>
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </Button>
                  <Button size="sm" variant="navy" loading={saving} onClick={() => void handleSave()}>
                    <Save className="w-3.5 h-3.5" /> Save Changes
                  </Button>
                </div>
              </div>
            </Card>

            {/* Priorities */}
            <Card className="p-6">
              <h2 className="text-xl font-medium text-charcoal mb-4">Major Priorities</h2>
              <div className="space-y-4">
                {selected.priorities.map((p, idx) => (
                  <div key={idx} className="pb-4 border-b border-stone-border last:border-b-0 last:pb-0">
                    <h3 className="text-base font-medium text-charcoal">{idx + 1}. {p.title}</h3>
                    <p className="text-sm text-charcoal-soft mt-1">{p.rationale}</p>
                    {p.referenced_insight_ids && p.referenced_insight_ids.length > 0 && (
                      <div className="flex flex-wrap gap-2 mt-2">
                        {p.referenced_insight_ids.map((iid) => (
                          <Link
                            key={iid}
                            to={`/insights/${iid}`}
                            className="text-[11px] font-mono text-navy hover:underline"
                          >
                            insight {iid.slice(0, 8)} →
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>

            {/* Milestones */}
            {selected.monthly_milestones.length > 0 && (
              <Card className="p-6">
                <h2 className="text-xl font-medium text-charcoal mb-4">Monthly Milestones</h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                  {selected.monthly_milestones.map((m, idx) => (
                    <div key={idx} className="p-3.5 bg-ivory-dark border border-stone-border rounded-sm">
                      <p className="text-[11px] font-mono font-semibold text-terracotta uppercase">
                        {MONTH_NAMES[(m.month || 1) - 1]} {selected.target_year} · {m.focus}
                      </p>
                      <p className="text-charcoal-soft mt-1 text-xs leading-relaxed">{m.milestone}</p>
                    </div>
                  ))}
                </div>
              </Card>
            )}

            {/* Lists */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <Card className="p-5">
                <h3 className="text-lg font-medium text-charcoal mb-2">Goals to Continue</h3>
                <ul className="list-disc pl-4 space-y-1 text-sm text-charcoal-soft">
                  {selected.goals_to_continue.map((g, i) => <li key={i}>{g}</li>)}
                </ul>
              </Card>
              <Card className="p-5">
                <h3 className="text-lg font-medium text-charcoal mb-2">Goals to Reconsider</h3>
                <ul className="list-disc pl-4 space-y-1 text-sm text-charcoal-soft">
                  {selected.goals_to_reconsider.map((g, i) => <li key={i}>{g}</li>)}
                </ul>
              </Card>
              <Card className="p-5">
                <h3 className="text-lg font-medium text-charcoal mb-2">Suggested Habits</h3>
                <ul className="list-disc pl-4 space-y-1 text-sm text-charcoal-soft">
                  {selected.suggested_habits.map((h, i) => <li key={i}>{h}</li>)}
                </ul>
              </Card>
              <Card className="p-5">
                <h3 className="text-lg font-medium text-charcoal mb-2">Progress Indicators</h3>
                <ul className="list-disc pl-4 space-y-1 text-sm text-charcoal-soft">
                  {selected.progress_indicators.map((pi, i) => <li key={i}>{pi}</li>)}
                </ul>
              </Card>
            </div>

            {/* Risks */}
            {selected.risks.length > 0 && (
              <Card className="p-6">
                <h2 className="text-xl font-medium text-charcoal mb-3">Risks & Mitigations</h2>
                <ul className="space-y-2.5 text-sm">
                  {selected.risks.map((r, i) => (
                    <li key={i} className="p-3 bg-ivory-dark border border-stone-border rounded-sm">
                      <p className="font-medium text-charcoal">{r.risk}</p>
                      <p className="text-xs text-charcoal-soft mt-0.5">Mitigation: {r.mitigation}</p>
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
