import { Link } from 'react-router-dom';
import { ArrowRight, BookOpen, CheckCircle2, FileCheck2, MessageSquareQuote, Scale, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { EpistemicBadge } from '../components/ui/Badges';

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-ivory text-charcoal">
      {/* Header */}
      <header className="border-b border-stone-border">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/" className="font-editorial text-2xl tracking-tight text-charcoal">
            YearLens <span className="text-terracotta">AI</span>
          </Link>
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium bg-navy text-ivory hover:bg-navy-soft rounded-sm transition-colors"
              >
                Open Workspace <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="px-3.5 py-2 text-sm font-medium text-charcoal-soft hover:text-charcoal transition-colors"
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium bg-terracotta text-ivory hover:bg-terracotta-dark rounded-sm transition-colors"
                >
                  Create account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Editorial Hero */}
      <section className="max-w-6xl mx-auto px-6 pt-16 pb-20 md:pt-24 md:pb-24 border-b border-stone-border">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <div className="lg:col-span-7">
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta mb-4">
              Evidence-Grounded Year-in-Review Analyst
            </p>
            <h1 className="text-4xl sm:text-5xl lg:text-[56px] leading-[1.08] font-medium text-charcoal mb-6">
              Read your year with the rigor of an annual report.
            </h1>
            <p className="text-base sm:text-lg text-charcoal-soft leading-relaxed max-w-xl mb-8">
              YearLens AI analyzes your journals, calendars, expenses, project logs, and goals—separating
              deterministic facts from AI interpretations and anchoring every finding to verifiable source records.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link
                to={user ? '/dashboard' : '/register'}
                className="inline-flex items-center gap-2 px-6 py-3 text-sm font-medium bg-terracotta text-ivory hover:bg-terracotta-dark rounded-sm transition-colors"
              >
                {user ? 'Go to Dashboard' : 'Start your review'} <ArrowRight className="w-4 h-4" />
              </Link>
              {user ? (
                <Link
                  to="/settings"
                  className="inline-flex items-center gap-2 px-5 py-3 text-sm font-medium bg-ivory border border-stone-border text-charcoal hover:bg-stone-surface rounded-sm transition-colors"
                >
                  Explore Demo Mode
                </Link>
              ) : (
                <a
                  href="#methodology"
                  className="inline-flex items-center gap-2 px-5 py-3 text-sm font-medium bg-ivory border border-stone-border text-charcoal hover:bg-stone-surface rounded-sm transition-colors"
                >
                  How it works
                </a>
              )}
            </div>
            <p className="text-xs text-ink-muted mt-5">
              Supports CSV, XLSX, PDF (selectable text), DOCX, TXT, Markdown, and ICS calendar exports up to 10 MB per file.
            </p>
          </div>

          {/* Epistemic Taxonomy Folio */}
          <aside className="lg:col-span-5 border border-stone-border bg-ivory-dark p-6 sm:p-7 rounded-sm">
            <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-muted pb-3 mb-4 border-b border-stone-border">
              Epistemic Contract
            </p>
            <p className="font-editorial text-xl text-charcoal mb-5">
              Every finding declares what the records actually support.
            </p>
            <ul className="space-y-4 text-sm">
              <li className="pb-4 border-b border-stone-border/70">
                <div className="mb-1.5"><EpistemicBadge classification="FACT" /></div>
                <p className="text-charcoal-soft leading-relaxed">Computed deterministically in Python from stored records before any AI call.</p>
              </li>
              <li className="pb-4 border-b border-stone-border/70">
                <div className="mb-1.5"><EpistemicBadge classification="INTERPRETATION" /></div>
                <p className="text-charcoal-soft leading-relaxed">Structured synthesis anchored strictly to verified record IDs in your workspace.</p>
              </li>
              <li className="pb-4 border-b border-stone-border/70">
                <div className="mb-1.5"><EpistemicBadge classification="HYPOTHESIS" /></div>
                <p className="text-charcoal-soft leading-relaxed">Plausible patterns capped at medium confidence until additional context confirms them.</p>
              </li>
              <li>
                <div className="mb-1.5"><EpistemicBadge classification="INSUFFICIENT_EVIDENCE" /></div>
                <p className="text-charcoal-soft leading-relaxed">Explicit disclosure whenever periods are missing or records cannot justify a claim.</p>
              </li>
            </ul>
          </aside>
        </div>
      </section>

      {/* Capabilities */}
      <section id="methodology" className="max-w-6xl mx-auto px-6 py-20 border-b border-stone-border">
        <div className="max-w-2xl mb-12">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-navy mb-2">
            Methodology
          </p>
          <h2 className="text-3xl sm:text-4xl font-medium text-charcoal">
            Built for honesty over hype.
          </h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-x-10 gap-y-10">
          {[
            {
              icon: FileCheck2,
              title: 'Multi-Format Ingestion',
              text: 'Upload journals, spreadsheets, documents, and calendar exports. Files are validated by signature, stored privately, normalised, and linked back to exact row, page, or event references.',
            },
            {
              icon: BookOpen,
              title: 'Deterministic First',
              text: 'Monthly counts, goal completion rates, postponed goals, per-currency expense totals, and missing periods are calculated reproducibly in Python—never treating missing data as zero.',
            },
            {
              icon: CheckCircle2,
              title: 'Verified Citations Only',
              text: 'Every AI-generated insight passes Pydantic schema validation and workspace ownership checks. Fabricated or inaccessible record IDs are stripped automatically.',
            },
            {
              icon: MessageSquareQuote,
              title: 'Ask Your Year',
              text: 'Ask follow-up questions grounded in your uploaded records and monthly metrics, with full conversation history and explicit source references.',
            },
            {
              icon: Scale,
              title: 'Reality Check',
              text: 'Challenge any interpretation with personal context. YearLens AI reassesses without overwriting original source data and tracks what changed vs. what remained unchanged.',
            },
            {
              icon: ShieldCheck,
              title: 'Private by Architecture',
              text: 'Argon2id passwords, HttpOnly server-side sessions, CSRF protection, private Supabase Storage, and short-lived signed download URLs for exported PDF reports.',
            },
          ].map(({ icon: Icon, title, text }) => (
            <div key={title} className="border-t border-stone-border pt-5">
              <Icon className="w-5 h-5 text-navy mb-3" aria-hidden="true" />
              <h3 className="text-xl font-medium text-charcoal mb-2">{title}</h3>
              <p className="text-sm text-charcoal-soft leading-relaxed">{text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="max-w-6xl mx-auto px-6 py-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs text-ink-muted">
        <div>
          <span className="font-editorial text-sm text-charcoal">YearLens AI</span>
          <span className="mx-2">·</span>
          <span>Evidence-grounded personal annual analyst</span>
        </div>
        <div className="flex items-center gap-5">
          <Link to="/login" className="hover:text-charcoal transition-colors">Sign in</Link>
          <Link to="/register" className="hover:text-charcoal transition-colors">Create account</Link>
        </div>
      </footer>
    </div>
  );
}
