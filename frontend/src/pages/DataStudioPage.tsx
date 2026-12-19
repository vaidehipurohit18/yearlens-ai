import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Eye, FileSpreadsheet, Trash2, UploadCloud } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest, formatBytes, formatShortDate, uploadFileWithProgress } from '../api/client';
import type { DataSource, ExtractedRecord, Paginated, UploadedFile } from '../api/types';
import {
  Alert,
  Button,
  Card,
  EmptyState,
  Input,
  Label,
  LoadingState,
  PageHeader,
  Pagination,
  Select,
} from '../components/ui/Primitives';
import { StatusBadge } from '../components/ui/Badges';

const SOURCE_TYPES = ['mixed', 'journal', 'calendar', 'expenses', 'projects', 'goals', 'activities', 'reflections'];

export function DataStudioPage() {
  const { activeWorkspace } = useAuth();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [sources, setSources] = useState<DataSource[]>([]);
  const [uploads, setUploads] = useState<Paginated<UploadedFile> | null>(null);
  const [uploadPage, setUploadPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Upload form
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [sourceName, setSourceName] = useState('');
  const [sourceType, setSourceType] = useState('mixed');
  const [existingSourceId, setExistingSourceId] = useState('');
  const [isPrivate, setIsPrivate] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);

  // Record inspector drawer/panel
  const [inspectTarget, setInspectTarget] = useState<{ kind: 'upload' | 'source'; id: string; title: string } | null>(null);
  const [records, setRecords] = useState<Paginated<ExtractedRecord> | null>(null);
  const [recPage, setRecPage] = useState(1);
  const [recLoading, setRecLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    try {
      const [srcRes, upRes] = await Promise.all([
        apiRequest<DataSource[]>(`/api/v1/sources?workspace_id=${activeWorkspace.id}`),
        apiRequest<Paginated<UploadedFile>>(`/api/v1/uploads?workspace_id=${activeWorkspace.id}&page=${uploadPage}&page_size=10`),
      ]);
      setSources(srcRes);
      setUploads(upRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load workspace sources.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace, uploadPage]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    if (!inspectTarget) return;
    let cancelled = false;
    setRecLoading(true);
    const base =
      inspectTarget.kind === 'upload'
        ? `/api/v1/uploads/${inspectTarget.id}/records`
        : `/api/v1/sources/${inspectTarget.id}/records`;
    apiRequest<Paginated<ExtractedRecord>>(`${base}?page=${recPage}&page_size=25`)
      .then((res) => {
        if (!cancelled) setRecords(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : 'Unable to load extracted records.');
      })
      .finally(() => {
        if (!cancelled) setRecLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [inspectTarget, recPage]);

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace || !selectedFile) return;
    if (selectedFile.size > 10 * 1024 * 1024) {
      setError('File exceeds the 10 MB maximum upload limit.');
      return;
    }
    setError(null);
    setNotice(null);
    setUploading(true);
    setProgress(5);
    try {
      const fd = new FormData();
      fd.append('workspace_id', activeWorkspace.id);
      if (existingSourceId) fd.append('source_id', existingSourceId);
      fd.append('source_type', sourceType);
      if (sourceName.trim()) fd.append('source_name', sourceName.trim());
      fd.append('is_private', String(isPrivate));
      fd.append('file', selectedFile);

      const res = await uploadFileWithProgress(fd, setProgress);
      setNotice(
        `Uploaded "${res.original_filename}" — status: ${res.processing_status}, ${res.record_count} record(s) extracted${
          res.skipped_count > 0 ? `, ${res.skipped_count} skipped` : ''
        }.`,
      );
      setSelectedFile(null);
      setSourceName('');
      if (fileInputRef.current) fileInputRef.current.value = '';
      setProgress(0);
      await loadData();
      setInspectTarget({ kind: 'upload', id: res.id, title: res.original_filename });
      setRecPage(1);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Upload failed.');
      setProgress(0);
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteUpload = async (uf: UploadedFile) => {
    if (!window.confirm(`Delete "${uf.original_filename}" and all extracted records from this file?`)) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/uploads/${uf.id}`, { method: 'DELETE' });
      setNotice(`Deleted "${uf.original_filename}".`);
      if (inspectTarget?.id === uf.id) setInspectTarget(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete file.');
    }
  };

  const handleDeleteSource = async (src: DataSource) => {
    if (!window.confirm(`Delete source "${src.name}" and all linked files and records?`)) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/sources/${src.id}`, { method: 'DELETE' });
      setNotice(`Deleted source "${src.name}".`);
      if (inspectTarget?.id === src.id) setInspectTarget(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete source.');
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Ingestion & Normalisation"
        title="Data Studio"
        description="Upload journals, calendars, expenses, goals, and project logs (max 10 MB each). Original files are stored privately and every extracted record keeps its source reference."
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}
      {notice && <Alert variant="success" className="mb-5">{notice}</Alert>}

      {/* Upload Form */}
      <Card className="p-6 mb-8 bg-ivory-dark">
        <h2 className="text-xl font-medium text-charcoal mb-4 flex items-center gap-2">
          <UploadCloud className="w-5 h-5 text-terracotta" aria-hidden="true" />
          Upload a Source File
        </h2>
        <form onSubmit={handleUpload} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-5">
            <Label htmlFor="studio-file">Document (CSV, XLSX, PDF, DOCX, TXT, MD, ICS)</Label>
            <input
              ref={fileInputRef}
              id="studio-file"
              type="file"
              accept=".csv,.xlsx,.pdf,.docx,.txt,.md,.ics"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="w-full text-xs bg-ivory border border-stone-border rounded-sm px-3 py-2 file:mr-3 file:border-0 file:bg-stone-surface file:text-charcoal file:px-2.5 file:py-1 file:rounded-sm file:cursor-pointer"
            />
          </div>
          <div className="md:col-span-3">
            <Label htmlFor="studio-source-type">Source Type</Label>
            <Select id="studio-source-type" value={sourceType} onChange={(e) => setSourceType(e.target.value)}>
              {SOURCE_TYPES.map((t) => (
                <option key={t} value={t} className="capitalize">
                  {t}
                </option>
              ))}
            </Select>
          </div>
          <div className="md:col-span-4">
            <Label htmlFor="studio-source-existing">Attach to Source (optional)</Label>
            <Select
              id="studio-source-existing"
              value={existingSourceId}
              onChange={(e) => setExistingSourceId(e.target.value)}
            >
              <option value="">Create new source automatically</option>
              {sources.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </Select>
          </div>
          {!existingSourceId && (
            <div className="md:col-span-5">
              <Label htmlFor="studio-source-name">Custom Source Name (optional)</Label>
              <Input
                id="studio-source-name"
                value={sourceName}
                onChange={(e) => setSourceName(e.target.value)}
                placeholder="e.g. 2025 Personal Journal"
              />
            </div>
          )}
          <div className="md:col-span-4 flex items-center gap-2 pb-2">
            <input
              id="studio-private"
              type="checkbox"
              checked={isPrivate}
              onChange={(e) => setIsPrivate(e.target.checked)}
              className="w-4 h-4 accent-navy"
            />
            <label htmlFor="studio-private" className="text-xs text-charcoal-soft cursor-pointer">
              Mark records private (exclude from public-safe PDF exports)
            </label>
          </div>
          <div className="md:col-span-3 md:col-start-10 flex justify-end">
            <Button type="submit" loading={uploading} disabled={!selectedFile} className="w-full">
              Upload & Extract
            </Button>
          </div>
        </form>

        {uploading && (
          <div className="mt-4">
            <div className="flex justify-between text-xs text-charcoal-soft mb-1">
              <span>Uploading & processing records…</span>
              <span className="font-mono">{progress}%</span>
            </div>
            <div className="w-full h-1.5 bg-stone-border rounded-sm overflow-hidden">
              <div className="h-full bg-terracotta transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>
        )}
        <p className="text-[11px] text-ink-muted mt-3">
          Scanned/image-only PDF OCR is out of scope in v1; PDFs must contain selectable text.
        </p>
      </Card>

      {loading ? (
        <LoadingState message="Loading sources and upload history…" />
      ) : (
        <div className="space-y-8">
          {/* Upload History */}
          <section>
            <h2 className="text-2xl font-medium text-charcoal mb-3">Upload History</h2>
            {!uploads || uploads.items.length === 0 ? (
              <EmptyState
                icon={<FileSpreadsheet className="w-5 h-5" />}
                title="No files uploaded yet"
                description="Uploaded documents will appear here with extraction status, record counts, warnings, and errors."
              />
            ) : (
              <Card className="p-0 overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm border-collapse">
                    <thead>
                      <tr className="bg-stone-surface/60 border-b border-stone-border text-[11px] uppercase tracking-[0.08em] text-ink-muted">
                        <th className="py-3 px-4 font-semibold">File</th>
                        <th className="py-3 px-4 font-semibold">Status</th>
                        <th className="py-3 px-4 font-semibold text-right">Records</th>
                        <th className="py-3 px-4 font-semibold text-right">Size</th>
                        <th className="py-3 px-4 font-semibold">Uploaded</th>
                        <th className="py-3 px-4 font-semibold text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-stone-border">
                      {uploads.items.map((uf) => (
                        <tr key={uf.id} className="hover:bg-ivory-dark/50">
                          <td className="py-3 px-4">
                            <p className="font-medium text-charcoal">{uf.original_filename}</p>
                            {uf.is_private && (
                              <span className="text-[10px] uppercase tracking-[0.08em] text-terracotta font-semibold">
                                Private
                              </span>
                            )}
                            {uf.extraction_errors.length > 0 && (
                              <ul className="text-xs text-terracotta-dark mt-1 space-y-0.5">
                                {uf.extraction_errors.map((errMsg, idx) => (
                                  <li key={idx}>{errMsg}</li>
                                ))}
                              </ul>
                            )}
                            {uf.extraction_warnings.length > 0 && (
                              <ul className="text-xs text-ochre mt-0.5 space-y-0.5">
                                {uf.extraction_warnings.map((warnMsg, idx) => (
                                  <li key={idx}>{warnMsg}</li>
                                ))}
                              </ul>
                            )}
                          </td>
                          <td className="py-3 px-4"><StatusBadge status={uf.processing_status} /></td>
                          <td className="py-3 px-4 text-right font-mono text-xs tabular-nums">
                            {uf.record_count}
                            {uf.skipped_count > 0 && <span className="text-ink-muted"> ({uf.skipped_count} skip)</span>}
                          </td>
                          <td className="py-3 px-4 text-right font-mono text-xs tabular-nums">{formatBytes(uf.size_bytes)}</td>
                          <td className="py-3 px-4 text-xs text-charcoal-soft whitespace-nowrap">{formatShortDate(uf.created_at)}</td>
                          <td className="py-3 px-4 text-right whitespace-nowrap">
                            <div className="inline-flex items-center gap-1">
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => {
                                  setInspectTarget({ kind: 'upload', id: uf.id, title: uf.original_filename });
                                  setRecPage(1);
                                }}
                                aria-label={`Inspect records from ${uf.original_filename}`}
                              >
                                <Eye className="w-3.5 h-3.5" /> Inspect
                              </Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => handleDeleteUpload(uf)}
                                aria-label={`Delete ${uf.original_filename}`}
                                className="text-terracotta-dark hover:bg-terracotta-tint"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </Button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="px-4 pb-4">
                  <Pagination
                    page={uploadPage}
                    pageSize={10}
                    total={uploads.total}
                    onPageChange={setUploadPage}
                  />
                </div>
              </Card>
            )}
          </section>

          {/* Logical Data Sources */}
          <section>
            <h2 className="text-2xl font-medium text-charcoal mb-3">Data Sources</h2>
            {sources.length === 0 ? (
              <p className="text-sm text-charcoal-soft">Sources are created automatically when you upload a file.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {sources.map((src) => (
                  <Card key={src.id} className="p-5 flex flex-col justify-between">
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="text-lg font-medium text-charcoal">{src.name}</h3>
                        <span className="text-[10px] uppercase tracking-[0.08em] px-2 py-0.5 bg-stone-surface text-charcoal-soft rounded-sm border border-stone-border">
                          {src.source_type}
                        </span>
                      </div>
                      <p className="text-xs text-charcoal-soft mt-1">
                        {src.file_count} file{src.file_count === 1 ? '' : 's'} · {src.record_count} normalised record{src.record_count === 1 ? '' : 's'}
                      </p>
                    </div>
                    <div className="flex items-center justify-end gap-2 mt-4 pt-3 border-t border-stone-border">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => {
                          setInspectTarget({ kind: 'source', id: src.id, title: src.name });
                          setRecPage(1);
                        }}
                      >
                        <Eye className="w-3.5 h-3.5" /> View Records
                      </Button>
                      <Button size="sm" variant="danger" onClick={() => handleDeleteSource(src)}>
                        Delete
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </section>

          {/* Extracted Record Inspector */}
          {inspectTarget && (
            <section className="pt-4 border-t border-stone-border">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <p className="text-[10px] uppercase tracking-[0.12em] text-terracotta font-semibold">Record Inspector</p>
                  <h2 className="text-2xl font-medium text-charcoal">{inspectTarget.title}</h2>
                </div>
                <Button size="sm" variant="secondary" onClick={() => setInspectTarget(null)}>
                  Close
                </Button>
              </div>
              {recLoading ? (
                <LoadingState message="Loading extracted records…" />
              ) : !records || records.items.length === 0 ? (
                <Card className="p-6 text-sm text-charcoal-soft">No records were extracted for this selection.</Card>
              ) : (
                <Card className="p-0 overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs border-collapse">
                      <thead>
                        <tr className="bg-stone-surface/60 border-b border-stone-border text-[10px] uppercase tracking-[0.08em] text-ink-muted">
                          <th className="py-2.5 px-3 font-semibold">Date</th>
                          <th className="py-2.5 px-3 font-semibold">Type</th>
                          <th className="py-2.5 px-3 font-semibold">Title & Details</th>
                          <th className="py-2.5 px-3 font-semibold">Status</th>
                          <th className="py-2.5 px-3 font-semibold text-right">Value</th>
                          <th className="py-2.5 px-3 font-semibold">Ref</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-stone-border">
                        {records.items.map((r) => (
                          <tr key={r.id}>
                            <td className="py-2.5 px-3 font-mono whitespace-nowrap">{r.record_date || '—'}</td>
                            <td className="py-2.5 px-3 whitespace-nowrap">{r.record_type.replace(/_/g, ' ')}</td>
                            <td className="py-2.5 px-3">
                              <p className="font-medium text-charcoal">{r.title}</p>
                              {r.content && r.content !== r.title && (
                                <p className="text-charcoal-soft line-clamp-2 mt-0.5">{r.content}</p>
                              )}
                            </td>
                            <td className="py-2.5 px-3"><StatusBadge status={r.extraction_status} /></td>
                            <td className="py-2.5 px-3 text-right font-mono whitespace-nowrap">
                              {r.numeric_value !== null
                                ? `${r.currency ? `${r.currency} ` : ''}${r.numeric_value}${r.unit ? ` ${r.unit}` : ''}`
                                : '—'}
                            </td>
                            <td className="py-2.5 px-3 font-mono text-ink-muted whitespace-nowrap">{r.source_ref}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="px-4 pb-4">
                    <Pagination page={recPage} pageSize={25} total={records.total} onPageChange={setRecPage} />
                  </div>
                </Card>
              )}
            </section>
          )}
        </div>
      )}
    </div>
  );
}
