import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from 'react';
import { AlertCircle, CheckCircle2, Info, Loader2 } from 'lucide-react';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'navy' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  className = '',
  children,
  ...rest
}: ButtonProps) {
  const variants = {
    primary: 'bg-terracotta text-ivory hover:bg-terracotta-dark border-terracotta',
    navy: 'bg-navy text-ivory hover:bg-navy-soft border-navy',
    secondary: 'bg-ivory text-charcoal hover:bg-stone-surface border-stone-border',
    danger: 'bg-ivory text-terracotta-dark hover:bg-terracotta-tint border-terracotta/40',
    ghost: 'bg-transparent text-charcoal-soft hover:bg-stone-surface/70 border-transparent',
  };
  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-2.5 text-sm',
  };
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 font-medium border rounded-sm transition-colors cursor-pointer disabled:opacity-55 disabled:cursor-not-allowed ${variants[variant]} ${sizes[size]} ${className}`}
      {...rest}
    >
      {loading && <Loader2 className="w-3.5 h-3.5 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Card({
  children,
  className = '',
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={`bg-ivory border border-stone-border rounded-sm ${className}`}>
      {children}
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 pb-6 border-b border-stone-border mb-6">
      <div>
        {eyebrow && (
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta mb-1.5">
            {eyebrow}
          </p>
        )}
        <h1 className="text-3xl md:text-[34px] leading-tight text-charcoal font-medium">
          {title}
        </h1>
        {description && (
          <p className="text-sm text-charcoal-soft mt-1.5 max-w-2xl leading-relaxed">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>}
    </div>
  );
}

export function Label({ htmlFor, children }: { htmlFor: string; children: ReactNode }) {
  return (
    <label htmlFor={htmlFor} className="block text-xs font-medium text-charcoal mb-1.5">
      {children}
    </label>
  );
}

export function Input({ className = '', ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={`w-full px-3 py-2 text-sm bg-ivory border border-stone-border rounded-sm text-charcoal placeholder:text-ink-muted/70 focus:border-navy focus:outline-none transition-colors ${className}`}
      {...rest}
    />
  );
}

export function Select({ className = '', children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={`w-full px-3 py-2 text-sm bg-ivory border border-stone-border rounded-sm text-charcoal focus:border-navy focus:outline-none transition-colors ${className}`}
      {...rest}
    >
      {children}
    </select>
  );
}

export function Textarea({ className = '', ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={`w-full px-3 py-2 text-sm bg-ivory border border-stone-border rounded-sm text-charcoal placeholder:text-ink-muted/70 focus:border-navy focus:outline-none transition-colors ${className}`}
      {...rest}
    />
  );
}

export function Alert({
  variant = 'info',
  title,
  children,
  className = '',
}: {
  variant?: 'error' | 'success' | 'info' | 'warning';
  title?: string;
  children: ReactNode;
  className?: string;
}) {
  const styles = {
    error: 'bg-terracotta-tint border-terracotta/35 text-terracotta-dark',
    success: 'bg-sage-tint border-sage/35 text-sage',
    warning: 'bg-ochre-tint border-ochre/35 text-ochre',
    info: 'bg-navy-tint border-navy/25 text-navy',
  };
  const Icon = variant === 'error' ? AlertCircle : variant === 'success' ? CheckCircle2 : Info;
  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={`flex items-start gap-2.5 px-4 py-3 text-sm border rounded-sm ${styles[variant]} ${className}`}
    >
      <Icon className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold mb-0.5">{title}</p>}
        <div className="leading-relaxed">{children}</div>
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="border border-dashed border-stone-muted bg-ivory-dark/60 rounded-sm px-6 py-12 text-center">
      {icon && <div className="inline-flex items-center justify-center w-10 h-10 rounded-sm bg-stone-surface text-navy mb-3">{icon}</div>}
      <h3 className="text-xl font-medium text-charcoal mb-1.5">{title}</h3>
      <p className="text-sm text-charcoal-soft max-w-md mx-auto leading-relaxed mb-5">{description}</p>
      {action}
    </div>
  );
}

export function LoadingState({ message = 'Loading…' }: { message?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-ink-muted gap-3" role="status">
      <Loader2 className="w-5 h-5 animate-spin text-navy" aria-hidden="true" />
      <span className="text-sm">{message}</span>
    </div>
  );
}

export function Pagination({
  page,
  pageSize,
  total,
  onPageChange,
}: {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (next: number) => void;
}) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  if (totalPages <= 1) return null;
  return (
    <div className="flex items-center justify-between pt-4 mt-4 border-t border-stone-border text-xs text-charcoal-soft">
      <span className="tabular-nums">
        Page {page} of {totalPages} ({total} total)
      </span>
      <div className="flex items-center gap-2">
        <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          Previous
        </Button>
        <Button size="sm" variant="secondary" disabled={page >= totalPages} onClick={() => onPageChange(page + 1)}>
          Next
        </Button>
      </div>
    </div>
  );
}
