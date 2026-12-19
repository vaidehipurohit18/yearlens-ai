import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { MessageSquarePlus, Send, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiRequest, formatShortDate } from '../api/client';
import type { AskTurnResponse, Conversation } from '../api/types';
import { Alert, Button, Card, EmptyState, Input, LoadingState, PageHeader } from '../components/ui/Primitives';
import { EpistemicBadge } from '../components/ui/Badges';

export function AskYourYearPage() {
  const { activeWorkspace, targetYear } = useAuth();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConv, setActiveConv] = useState<Conversation | null>(null);
  const [followUps, setFollowUps] = useState<string[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadList = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    setError(null);
    try {
      const list = await apiRequest<Conversation[]>(`/api/v1/conversations?workspace_id=${activeWorkspace.id}`);
      setConversations(list);
      if (list.length > 0) {
        const detail = await apiRequest<Conversation>(`/api/v1/conversations/${list[0].id}`);
        setActiveConv(detail);
      } else {
        setActiveConv(null);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load conversations.');
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  const selectConversation = async (id: string) => {
    setError(null);
    setFollowUps([]);
    try {
      const detail = await apiRequest<Conversation>(`/api/v1/conversations/${id}`);
      setActiveConv(detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to open conversation.');
    }
  };

  const createConversation = async (): Promise<Conversation | null> => {
    if (!activeWorkspace) return null;
    setError(null);
    try {
      const conv = await apiRequest<Conversation>('/api/v1/conversations', {
        method: 'POST',
        body: {
          workspace_id: activeWorkspace.id,
          target_year: targetYear,
          title: `${targetYear} Review Q&A`,
        },
      });
      setConversations((prev) => [conv, ...prev]);
      setActiveConv(conv);
      setFollowUps([]);
      return conv;
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to create conversation.');
      return null;
    }
  };

  const deleteConversation = async (id: string) => {
    if (!window.confirm('Delete this conversation and all messages?')) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/conversations/${id}`, { method: 'DELETE' });
      const remaining = conversations.filter((c) => c.id !== id);
      setConversations(remaining);
      if (activeConv?.id === id) {
        if (remaining.length > 0) {
          await selectConversation(remaining[0].id);
        } else {
          setActiveConv(null);
        }
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete conversation.');
    }
  };

  const submitQuestion = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setSending(true);
    setError(null);
    try {
      const conv = activeConv || (await createConversation());
      if (!conv) return;
      const turn = await apiRequest<AskTurnResponse>(`/api/v1/conversations/${conv.id}/messages`, {
        method: 'POST',
        body: { content: trimmed },
      });
      setActiveConv((prev) => {
        const base = prev && prev.id === conv.id ? prev : conv;
        return {
          ...base,
          messages: [...(base.messages || []), turn.user_message, turn.assistant_message],
        };
      });
      setFollowUps(turn.follow_up_questions || []);
      setQuestion('');
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Could not get a response from Gemini. Please try again.',
      );
      if (activeConv) {
        // Reload conversation so user's saved question remains visible even if AI failed
        await selectConversation(activeConv.id);
      }
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void submitQuestion(question);
  };

  return (
    <div>
      <PageHeader
        eyebrow={`Grounded Dialogue · ${targetYear}`}
        title="Ask Your Year"
        description="Ask questions directly against your uploaded records and analytics. Every AI answer returns verified record citations or states INSUFFICIENT_EVIDENCE honestly."
        actions={
          <Button size="sm" variant="navy" onClick={() => void createConversation()}>
            <MessageSquarePlus className="w-3.5 h-3.5" /> New Thread
          </Button>
        }
      />

      {error && <Alert variant="error" className="mb-5">{error}</Alert>}

      {loading ? (
        <LoadingState message="Loading conversations…" />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Thread list */}
          <Card className="lg:col-span-4 p-4 bg-ivory-dark h-fit">
            <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-muted mb-3">
              Threads ({conversations.length})
            </p>
            {conversations.length === 0 ? (
              <p className="text-xs text-charcoal-soft leading-relaxed">
                Start a thread by clicking New Thread or typing your first question on the right.
              </p>
            ) : (
              <ul className="space-y-1.5">
                {conversations.map((c) => {
                  const selected = activeConv?.id === c.id;
                  return (
                    <li key={c.id} className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => void selectConversation(c.id)}
                        className={`flex-1 text-left px-3 py-2 text-xs rounded-sm border transition-colors cursor-pointer ${
                          selected
                            ? 'bg-ivory border-terracotta text-charcoal font-medium'
                            : 'bg-transparent border-transparent hover:bg-stone-surface/60 text-charcoal-soft'
                        }`}
                      >
                        <p className="truncate">{c.title}</p>
                        <p className="text-[10px] font-mono text-ink-muted mt-0.5">
                          {c.target_year} · {formatShortDate(c.updated_at)}
                        </p>
                      </button>
                      <button
                        type="button"
                        onClick={() => void deleteConversation(c.id)}
                        aria-label={`Delete ${c.title}`}
                        className="p-1.5 text-ink-muted hover:text-terracotta-dark cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </Card>

          {/* Active conversation */}
          <Card className="lg:col-span-8 flex flex-col min-h-[480px]">
            <div className="flex-1 p-6 space-y-5 overflow-y-auto max-h-[540px]">
              {!activeConv || activeConv.messages.length === 0 ? (
                <div className="space-y-5">
                  <EmptyState
                    title="Ask a grounded question"
                    description="Try asking about repeatedly postponed goals, monthly spending, major achievements, or gaps in your uploaded records."
                  />
                  <div className="flex flex-wrap justify-center gap-2">
                    {[
                      `Which goals did I postpone repeatedly in ${targetYear}?`,
                      `Summarize my recorded expenses for ${targetYear}.`,
                      `Which months are missing data in ${targetYear}?`,
                    ].map((starter) => (
                      <button
                        key={starter}
                        type="button"
                        disabled={sending}
                        onClick={() => void submitQuestion(starter)}
                        className="text-xs px-3 py-1.5 bg-ivory-dark border border-stone-border hover:border-navy text-charcoal-soft hover:text-charcoal rounded-sm transition-colors cursor-pointer"
                      >
                        {starter}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                activeConv.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`p-4 rounded-sm border ${
                      m.role === 'user'
                        ? 'bg-ivory-dark border-stone-border ml-6'
                        : 'bg-ivory border-navy/25 mr-6'
                    }`}
                  >
                    <div className="flex flex-wrap items-center gap-2 mb-2">
                      <span className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-muted">
                        {m.role === 'user' ? 'You' : 'YearLens AI'}
                      </span>
                      {m.classification && <EpistemicBadge classification={m.classification} />}
                      {m.ai_model && (
                        <span className="text-[10px] font-mono text-ink-muted">{m.ai_model}</span>
                      )}
                    </div>
                    <p className="text-sm text-charcoal leading-relaxed whitespace-pre-line">{m.content}</p>

                    {m.role === 'assistant' && (m.cited_evidence_ids.length > 0 || m.limitations.length > 0) && (
                      <div className="mt-3 pt-3 border-t border-stone-border space-y-2 text-[11px] text-charcoal-soft">
                        {m.cited_evidence_ids.length > 0 && (
                          <p className="font-mono text-navy">
                            Verified citations ({m.cited_evidence_ids.length}):{' '}
                            {m.cited_evidence_ids.map((id) => id.slice(0, 8)).join(', ')}
                          </p>
                        )}
                        {m.limitations.length > 0 && (
                          <p className="text-ink-muted">Limitations: {m.limitations.join(' ')}</p>
                        )}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>

            {/* Suggested Follow-ups */}
            {followUps.length > 0 && (
              <div className="px-6 py-3 border-t border-stone-border bg-ivory-dark/50 flex flex-wrap gap-2">
                {followUps.map((fq, idx) => (
                  <button
                    key={idx}
                    type="button"
                    disabled={sending}
                    onClick={() => void submitQuestion(fq)}
                    className="text-xs px-2.5 py-1 bg-ivory border border-stone-border hover:border-navy text-charcoal-soft rounded-sm transition-colors cursor-pointer"
                  >
                    {fq}
                  </button>
                ))}
              </div>
            )}

            {/* Input bar */}
            <form onSubmit={handleSubmit} className="p-4 border-t border-stone-border flex items-center gap-2 bg-ivory-dark">
              <Input
                aria-label="Ask a question about your year"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder={`Ask anything about your ${targetYear} records…`}
                disabled={sending}
              />
              <Button type="submit" loading={sending} disabled={!question.trim()}>
                <Send className="w-3.5 h-3.5" /> Ask
              </Button>
            </form>
          </Card>
        </div>
      )}
    </div>
  );
}
