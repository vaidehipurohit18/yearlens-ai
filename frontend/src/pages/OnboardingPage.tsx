import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Database, UploadCloud } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest } from '../api/client';
import type { DemoSeedResponse, Workspace } from '../api/types';
import { Alert, Button, Card, Input, Label, Select } from '../components/ui/Primitives';

export function OnboardingPage() {
  const { activeWorkspace, refreshSession, setActiveWorkspaceId, setTargetYear } = useAuth();
  const navigate = useNavigate();

  const [wsName, setWsName] = useState(activeWorkspace?.name || 'My 2025 Year in Review');
  const [wsYear, setWsYear] = useState(String(activeWorkspace?.default_year || 2025));
  const [saving, setSaving] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handlePersonalSetup = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      if (activeWorkspace && !activeWorkspace.is_demo) {
        await apiRequest<Workspace>(`/api/v1/workspaces/${activeWorkspace.id}`, {
          method: 'PATCH',
          body: { name: wsName.trim() || 'My YearLens Workspace', default_year: Number(wsYear) },
        });
      } else {
        const created = await apiRequest<Workspace>('/api/v1/workspaces', {
          method: 'POST',
          body: { name: wsName.trim() || 'My YearLens Workspace', default_year: Number(wsYear) },
        });
        await refreshSession();
        setActiveWorkspaceId(created.id);
      }
      setTargetYear(Number(wsYear));
      await refreshSession();
      navigate('/data-studio');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not configure workspace.');
    } finally {
      setSaving(false);
    }
  };

  const handleSeedDemo = async () => {
    setError(null);
    setSeeding(true);
    try {
      const res = await apiRequest<DemoSeedResponse>('/api/v1/demo/seed', { method: 'POST' });
      await refreshSession();
      setActiveWorkspaceId(res.workspace_id);
      setTargetYear(2025);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not seed demonstration workspace.');
    } finally {
      setSeeding(false);
    }
  };

  return (
    <div className="min-h-screen bg-ivory py-12 px-6">
      <div className="max-w-3xl mx-auto">
        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta mb-2">
          Workspace Setup
        </p>
        <h1 className="text-4xl font-medium text-charcoal mb-3">Prepare your annual review</h1>
        <p className="text-sm text-charcoal-soft leading-relaxed mb-8 max-w-xl">
          Start with your own private records, or explore an isolated synthetic demonstration workspace
          processed through the real analytics and evidence pipeline.
        </p>

        {error && (
          <Alert variant="error" className="mb-6">
            {error}
          </Alert>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card className="p-6 flex flex-col">
            <UploadCloud className="w-5 h-5 text-navy mb-3" aria-hidden="true" />
            <h2 className="text-2xl font-medium text-charcoal mb-2">Use my own data</h2>
            <p className="text-sm text-charcoal-soft mb-5 leading-relaxed">
              Name your workspace, pick your review year, and proceed directly to Data Studio to upload files.
            </p>
            <form onSubmit={handlePersonalSetup} className="space-y-4 mt-auto">
              <div>
                <Label htmlFor="onboard-ws-name">Workspace name</Label>
                <Input
                  id="onboard-ws-name"
                  value={wsName}
                  onChange={(e) => setWsName(e.target.value)}
                  required
                />
              </div>
              <div>
                <Label htmlFor="onboard-year">Primary review year</Label>
                <Select id="onboard-year" value={wsYear} onChange={(e) => setWsYear(e.target.value)}>
                  {[2023, 2024, 2025, 2026].map((y) => (
                    <option key={y} value={y}>{y}</option>
                  ))}
                </Select>
              </div>
              <Button type="submit" loading={saving} className="w-full">
                Continue to Data Studio <ArrowRight className="w-4 h-4" />
              </Button>
            </form>
          </Card>

          <Card className="p-6 bg-ivory-dark flex flex-col">
            <Database className="w-5 h-5 text-terracotta mb-3" aria-hidden="true" />
            <h2 className="text-2xl font-medium text-charcoal mb-2">Try synthetic demo</h2>
            <p className="text-sm text-charcoal-soft mb-4 leading-relaxed">
              Loads 4 curated synthetic files (journal, calendar, goals & milestones, expenses) into your own
              isolated demo workspace with 40 dated records and verified expected results.
            </p>
            <ul className="text-xs text-charcoal-soft space-y-1.5 mb-6 list-disc pl-4">
              <li>Explicitly labeled synthetic demonstration data.</li>
              <li>Real extraction, normalisation, analytics, and evidence links.</li>
              <li>Supports live Gemini Q&A and safe one-click reset.</li>
            </ul>
            <Button
              type="button"
              variant="navy"
              loading={seeding}
              onClick={handleSeedDemo}
              className="w-full mt-auto"
            >
              Seed Demo Workspace <ArrowRight className="w-4 h-4" />
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}
