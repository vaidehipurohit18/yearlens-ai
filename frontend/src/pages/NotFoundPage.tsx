import { Link } from 'react-router-dom';
import { Button } from '../components/ui/Primitives';

export function NotFoundPage() {
  return (
    <div className="min-h-screen bg-ivory flex items-center justify-center px-6">
      <div className="max-w-md w-full border border-stone-border bg-ivory-dark p-10 rounded-sm text-center">
        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta mb-2">
          Error 404
        </p>
        <h1 className="text-4xl font-medium text-charcoal mb-3">Page not found</h1>
        <p className="text-sm text-charcoal-soft mb-6 leading-relaxed">
          The page you requested does not exist or may have been moved.
        </p>
        <Link to="/">
          <Button>Return Home</Button>
        </Link>
      </div>
    </div>
  );
}
