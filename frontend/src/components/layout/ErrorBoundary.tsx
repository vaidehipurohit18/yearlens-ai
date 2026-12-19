import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Button } from '../ui/Primitives';

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { hasError: false, message: '' };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || 'An unexpected rendering error occurred.' };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('UI ErrorBoundary caught:', error.name, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-ivory flex items-center justify-center p-6">
          <div className="max-w-md w-full border border-stone-border bg-ivory-dark p-8 rounded-sm text-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta mb-2">
              Unexpected Error
            </p>
            <h1 className="text-2xl font-medium text-charcoal mb-2">Something went wrong</h1>
            <p className="text-sm text-charcoal-soft mb-6">{this.state.message}</p>
            <Button onClick={() => window.location.reload()}>Reload Application</Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
