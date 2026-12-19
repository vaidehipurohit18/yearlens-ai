import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Database, RefreshCw, Shield, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest } from '../api/client';
import type { DemoSeedResponse, DemoStatus, UserProfile, Workspace } from '../api/types';
import {
  Alert,
  Button,
  Card,
  Input,
  Label,
  PageHeader,
  Select,
} from '../components/ui/Primitives';

export function SettingsPage() {
  const { user, activeWorkspace, refreshSession, setActiveWorkspaceId, setTargetYear } = useAuth();

  // Profile
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [profileSaving, setProfileSaving] = useState(false);

  // Active workspace update
  const [wsName, setWsName] = useState(activeWorkspace?.name || '');
  const [wsYear, setWsYear] = useState(String(activeWorkspace?.default_year || 2025));
  const [wsSaving, setWsSaving] = useState(false);

  // New workspace
  const [newWsName, setNewWsName] = useState('');
  const [newWsYear, setNewWsYear] = useState('2025');
  const [creatingWs, setCreatingWs] = useState(false);

  // Demo
  const [demoStatus, setDemoStatus] = useState<DemoStatus | null>(null);
  const [demoBusy, setDemoBusy] = useState<'seed' | 'reset' | null>(null);

  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    setFullName(user?.full_name || '');
  }, [user]);

  useEffect(() => {
    setWsName(activeWorkspace?.name || '');
    setWsYear(String(activeWorkspace?.default_year || 2025));
  }, [activeWorkspace]);

  const loadDemoStatus = useCallback(async () => {
    try {
      const ds = await apiRequest<DemoStatus>('/api/v1/demo/status');
      setDemoStatus(ds);
    } catch {
      // Non-blocking
    }
  }, []);

  useEffect(() => {
    void loadDemoStatus();
  }, [loadDemoStatus]);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    if (!fullName.trim()) return;
    setProfileSaving(true);
    setError(null);
    setNotice(null);
    try {
      await apiRequest<UserProfile>('/api/v1/users/me', {
        method: 'PATCH',
        body: { full_name: fullName.trim() },
      });
      await refreshSession();
      setNotice('Profile updated.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not update profile.');
    } finally {
      setProfileSaving(false);
    }
  };

  const handleSaveWorkspace = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace) return;
    setWsSaving(true);
    setError(null);
    setNotice(null);
    try {
      await apiRequest<Workspace>(`/api/v1/workspaces/${activeWorkspace.id}`, {
        method: 'PATCH',
        body: { name: wsName.trim(), default_year: Number(wsYear) },
      });
      setTargetYear(Number(wsYear));
      await refreshSession();
      setNotice('Workspace settings updated.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not update workspace.');
    } finally {
      setWsSaving(false);
    }
  };

  const handleCreateWorkspace = async (e: FormEvent) => {
    e.preventDefault();
    if (!newWsName.trim()) return;
    setCreatingWs(true);
    setError(null);
    setNotice(null);
    try {
      const ws = await apiRequest<Workspace>('/api/v1/workspaces', {
        method: 'POST',
        body: { name: newWsName.trim(), default_year: Number(newWsYear) },
      });
      setNewWsName('');
      await refreshSession();
      setActiveWorkspaceId(ws.id);
      setNotice(`Created workspace "${ws.name}".`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not create workspace.');
    } finally {
      setCreatingWs(false);
    }
  };

  const handleDeleteWorkspace = async () => {
    if (!activeWorkspace || activeWorkspace.is_demo) return;
    if (!window.confirm(`Permanently delete workspace "${activeWorkspace.name}" and all its data?`)) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/workspaces/${activeWorkspace.id}`, { method: 'DELETE' });
      await refreshSession();
      setNotice('Workspace deleted.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete workspace.');
    }
  };

  const handleDemo = async (action: 'seed' | 'reset') => {
    if (action === 'reset' && !window.confirm('Reset your isolated demo workspace back to the canonical synthetic dataset?')) {
      return;
    }
    setDemoBusy(action);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<DemoSeedResponse>(`/api/v1/demo/${action}`, { method: 'POST' });
      await refreshSession();
      await loadDemoStatus();
      setActiveWorkspaceId(res.workspace_id);
      setTargetYear(2025);
      setNotice(
        action === 'seed'
          ? 'Synthetic demo workspace is ready and active.'
          : 'Synthetic demo workspace reset to canonical dataset.',
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : `Demo ${action} failed.`);
    } finally {
      setDemoBusy(null);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Account & Controls"
        title="Settings & Privacy"
        description="Manage your profile, workspaces, privacy posture, and isolated synthetic demonstration environment."
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}

      <div className="space-y-6">
        {/* Profile */}
        <Card className="p-6">
          <h2 className="text-xl font-medium text-charcoal mb-4">Profile</h2>
          <form onSubmit={handleSaveProfile} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
            <div className="md:col-span-5">
              <Label htmlFor="set-email">Email</Label>
              <Input id="set-email" value={user?.email || ''} disabled className="bg-stone-surface/50 text-ink-muted" />
            </div>
            <div className="md:col-span-5">
              <Label htmlFor="set-name">Full name</Label>
              <Input id="set-name" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
            <div className="md:col-span-2">
              <Button type="submit" loading={profileSaving} className="w-full">Save</Button>
            </div>
          </form>
        </Card>

        {/* Active Workspace */}
        {activeWorkspace && (
          <Card className="p-6">
            <h2 className="text-xl font-medium text-charcoal mb-4">Active Workspace</h2>
            <form onSubmit={handleSaveWorkspace} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
              <div className="md:col-span-6">
                <Label htmlFor="set-ws-name">Workspace name</Label>
                <Input id="set-ws-name" value={wsName} onChange={(e) => setWsName(e.target.value)} required />
              </div>
              <div className="md:col-span-3">
                <Label htmlFor="set-ws-year">Default year</Label>
                <Select id="set-ws-year" value={wsYear} onChange={(e) => setWsYear(e.target.value)}>
                  {[2023, 2024, 2025, 2026].map((y) => <option key={y} value={y}>{y}</option>)}
                </Select>
              </div>
              <div className="md:col-span-3">
                <Button type="submit" loading={wsSaving} className="w-full">Update Workspace</Button>
              </div>
            </form>
            {!activeWorkspace.is_demo && (
              <div className="mt-5 pt-4 border-t border-stone-border flex items-center justify-between gap-4">
                <p className="text-xs text-charcoal-soft">Deleting a workspace permanently removes its sources, uploads, records, insights, and reports.</p>
                <Button size="sm" variant="danger" onClick={() => void handleDeleteWorkspace()}>
                  <Trash2 className="w-3.5 h-3.5" /> Delete Workspace
                </Button>
              </div>
            )}
          </Card>
        )}

        {/* Create Workspace */}
        <Card className="p-6 bg-ivory-dark">
          <h2 className="text-xl font-medium text-charcoal mb-4">Create New Workspace</h2>
          <form onSubmit={handleCreateWorkspace} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
            <div className="md:col-span-6">
              <Label htmlFor="new-ws-name">Name</Label>
              <Input
                id="new-ws-name"
                value={newWsName}
                onChange={(e) => setNewWsName(e.target.value)}
                placeholder="e.g. 2026 Personal Archive"
                required
              />
            </div>
            <div className="md:col-span-3">
              <Label htmlFor="new-ws-year">Year</Label>
              <Select id="new-ws-year" value={newWsYear} onChange={(e) => setNewWsYear(e.target.value)}>
                {[2023, 2024, 2025, 2026].map((y) => <option key={y} value={y}>{y}</option>)}
              </Select>
            </div>
            <div className="md:col-span-3">
              <Button type="submit" variant="navy" loading={creatingWs} className="w-full">Create Workspace</Button>
            </div>
          </form>
        </Card>

        {/* Synthetic Demo Environment */}
        <Card className="p-6">
          <div className="flex items-start justify-between gap-4 mb-3">
            <div>
              <h2 className="text-xl font-medium text-charcoal flex items-center gap-2">
                <Database className="w-5 h-5 text-terracotta" aria-hidden="true" />
                Synthetic Demonstration Workspace
              </h2>
              <p className="text-sm text-charcoal-soft mt-1">
                Isolated per account so multiple evaluators never overwrite each other&apos;s state.
              </p>
            </div>
          </div>
          {demoStatus && (
            <p className="text-xs font-mono text-ink-muted mb-4">
              status: {demoStatus.exists ? 'active' : 'not seeded'} · sources: {demoStatus.source_count} · files: {demoStatus.file_count} · records: {demoStatus.record_count} · insights: {demoStatus.insight_count}
            </p>
          )}
          <div className="flex flex-wrap gap-3">
            <Button variant="navy" size="sm" loading={demoBusy === 'seed'} onClick={() => void handleDemo('seed')}>
              <Database className="w-3.5 h-3.5" /> Seed / Open Demo Workspace
            </Button>
            {demoStatus?.exists && (
              <>
                <Button variant="secondary" size="sm" loading={demoBusy === 'reset'} onClick={() => void handleDemo('reset')}>
                  <RefreshCw className="w-3.5 h-3.5" /> Reset Demo Data
                </Button>
                <Link to="/dashboard" className="inline-flex items-center text-xs font-medium text-navy hover:underline px-2">
                  Open Dashboard →
                </Link>
              </>
            )}
          </div>
        </Card>

        {/* Privacy Posture */}
        <Card className="p-6 bg-ivory-dark">
          <h2 className="text-xl font-medium text-charcoal flex items-center gap-2 mb-3">
            <Shield className="w-5 h-5 text-navy" aria-hidden="true" />
            Privacy & Security Posture
          </h2>
          <ul className="space-y-2 text-sm text-charcoal-soft list-disc pl-5 leading-relaxed">
            <li>Passwords are hashed with Argon2id. Sessions use opaque HttpOnly, SameSite=Lax, Secure cookies stored as SHA-256 hashes server-side.</li>
            <li>CSRF tokens live strictly in memory and are never written to browser localStorage or sessionStorage.</li>
            <li>Original documents and generated PDFs are stored in a private Supabase Storage bucket and accessed exclusively via short-lived signed URLs.</li>
            <li>Uploaded documents are treated as untrusted data isolated from AI system instructions to mitigate prompt injection.</li>
            <li>Deleting a file or source removes both the normalised database records and the private stored object.</li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
