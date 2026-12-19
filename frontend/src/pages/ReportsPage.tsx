import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Download, FileText, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest, formatBytes, formatShortDate } from '../api/client';
import type { ActionPlan, Report, SignedDownloadResponse } from '../api/types';
import {
  Alert,
  Button,
  Card,
  EmptyState,
  Input,
  Label,
  LoadingState,
  PageHeader,
  Select,
} from '../components/ui/Primitives';
import { StatusBadge } from '../components/ui/Badges';

export function ReportsPage() {
  const { activeWorkspace, targetYear } = useAuth();
  const [reports, setReports] = useState<Report[]>([]);
  const [plans, setPlans] = useState<ActionPlan[]>([]);
  const [title, setTitle] = useState(`YearLens AI — ${targetYear} Year in Review`);
  const [excludePrivate, setExcludePrivate] = useState(true);
  const [selectedPlanId, setSelectedPlanId] = useState('');

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [fallbackDownload, setFallbackDownload] = useState<{ title: string; url: string; expiresIn: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    setTitle(`YearLens AI — ${targetYear} Year in Review`);
  }, [targetYear]);

  const loadData = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    try {
      const [repRes, planRes] = await Promise.all([
        apiRequest<Report[]>(`/api/v1/reports?workspace_id=${activeWorkspace.id}`),
        apiRequest<ActionPlan[]>(`/api/v1/plans?workspace_id=${activeWorkspace.id}`),
      ]);
      setReports(repRes);
      setPlans(planRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load reports.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleGenerate = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace) return;
    setGenerating(true);
    setError(null);
    setNotice(null);
    try {
      const rep = await apiRequest<Report>('/api/v1/reports/generate', {
        method: 'POST',
        body: {
          workspace_id: activeWorkspace.id,
          target_year: targetYear,
          title: title.trim() || undefined,
          exclude_private: excludePrivate,
          action_plan_id: selectedPlanId || null,
        },
      });
      setReports((prev) => [rep, ...prev]);
      setNotice(`Generated "${rep.title}" (${formatBytes(rep.size_bytes)}) in private storage.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'PDF generation failed.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (reportId: string, reportTitle: string) => {
    setDownloadingId(reportId);
    setError(null);
    setFallbackDownload(null);
    try {
      const res = await apiRequest<SignedDownloadResponse>(`/api/v1/reports/${reportId}/download`);
      const win = window.open(res.download_url, '_blank', 'noopener,noreferrer');
      if (!win) {
        // Popup blocker prevented auto-open; expose temporary in-memory link
        setFallbackDownload({ title: reportTitle, url: res.download_url, expiresIn: res.expires_in_seconds });
        setNotice(`Your browser blocked the popup. Use the temporary download link below (valid for ${res.expires_in_seconds}s).`);
      } else {
        setNotice(`Opened short-lived download link (valid for ${res.expires_in_seconds}s).`);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to generate download link.');
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async (rep: Report) => {
    if (!window.confirm(`Delete report "${rep.title}" from private storage?`)) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/reports/${rep.id}`, { method: 'DELETE' });
      setReports((prev) => prev.filter((r) => r.id !== rep.id));
      setNotice('Report deleted.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete report.');
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Exportable Edition"
        title="Annual Reports"
        description="Build downloadable PDF reports stored in private Supabase Storage. Downloads use short-lived signed URLs issued only after ownership verification."
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}
      {fallbackDownload && (
        <div className="mb-5 p-4 border border-navy/25 bg-navy-tint rounded-sm flex flex-wrap items-center justify-between gap-3 text-sm">
          <span className="text-navy">Ready to download <strong>{fallbackDownload.title}</strong> (expires in {fallbackDownload.expiresIn}s).</span>
          <a
            href={fallbackDownload.url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => setFallbackDownload(null)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-navy text-ivory text-xs font-medium rounded-sm hover:bg-navy-soft"
          >
            <Download className="w-3.5 h-3.5" /> Open PDF
          </a>
        </div>
      )}

      <Card className="p-6 mb-8 bg-ivory-dark">
        <h2 className="text-xl font-medium text-charcoal mb-4">Generate Annual PDF Report</h2>
        <form onSubmit={handleGenerate} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-6">
            <Label htmlFor="rep-title">Report Title</Label>
            <Input id="rep-title" value={title} onChange={(e) => setTitle(e.target.value)} required />
          </div>
          <div className="md:col-span-6">
            <Label htmlFor="rep-plan">Include Year Ahead Plan (optional)</Label>
            <Select id="rep-plan" value={selectedPlanId} onChange={(e) => setSelectedPlanId(e.target.value)}>
              <option value="">None</option>
              {plans.map((p) => (
                <option key={p.id} value={p.id}>{p.title} ({p.target_year})</option>
              ))}
            </Select>
          </div>
          <div className="md:col-span-8 flex items-center gap-2 pb-1">
            <input
              id="rep-exclude-private"
              type="checkbox"
              checked={excludePrivate}
              onChange={(e) => setExcludePrivate(e.target.checked)}
              className="w-4 h-4 accent-navy"
            />
            <label htmlFor="rep-exclude-private" className="text-xs text-charcoal-soft cursor-pointer">
              Exclude private insights and excerpts from this PDF
            </label>
          </div>
          <div className="md:col-span-4 flex justify-end">
            <Button type="submit" loading={generating} className="w-full">
              <FileText className="w-3.5 h-3.5" /> Generate PDF
            </Button>
          </div>
        </form>
      </Card>

      {loading ? (
        <LoadingState message="Loading generated reports…" />
      ) : reports.length === 0 ? (
        <EmptyState
          icon={<FileText className="w-5 h-5" />}
          title="No PDF reports yet"
          description="Generate your first annual PDF report containing monthly metrics, insights, limitations, and optional next-year priorities."
        />
      ) : (
        <div className="space-y-3">
          {reports.map((rep) => (
            <Card key={rep.id} className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <StatusBadge status={rep.status} />
                  <span className="font-mono text-xs text-ink-muted">{rep.target_year}</span>
                  {rep.exclude_private && (
                    <span className="text-[10px] uppercase tracking-[0.08em] px-1.5 py-0.5 bg-stone-surface text-charcoal-soft border border-stone-border rounded-sm">
                      Private Excluded
                    </span>
                  )}
                </div>
                <h3 className="text-lg font-medium text-charcoal">{rep.title}</h3>
                <p className="text-xs text-ink-muted font-mono mt-0.5">
                  {formatBytes(rep.size_bytes)} · {formatShortDate(rep.created_at)}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <Button
                  size="sm"
                  variant="navy"
                  loading={downloadingId === rep.id}
                  onClick={() => void handleDownload(rep.id, rep.title)}
                >
                  <Download className="w-3.5 h-3.5" /> Download PDF
                </Button>
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => void handleDelete(rep)}
                  aria-label={`Delete ${rep.title}`}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
