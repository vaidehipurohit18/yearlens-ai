import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ApiError } from '../api/client';
import { Alert, Button, Input, Label } from '../components/ui/Primitives';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError('Please enter both your email address and password.');
      return;
    }
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError('Unable to sign in right now. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-ivory flex flex-col">
      <header className="border-b border-stone-border px-6 py-4">
        <Link to="/" className="font-editorial text-2xl text-charcoal">
          YearLens <span className="text-terracotta">AI</span>
        </Link>
      </header>
      <main className="flex-1 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md border border-stone-border bg-ivory-dark p-8 rounded-sm">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta mb-2">
            Account Access
          </p>
          <h1 className="text-3xl font-medium text-charcoal mb-2">Sign in</h1>
          <p className="text-sm text-charcoal-soft mb-6">
            Access your private YearLens AI workspaces and annual reports.
          </p>

          {error && (
            <Alert variant="error" className="mb-5">
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <div>
              <Label htmlFor="login-email">Email address</Label>
              <Input
                id="login-email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div>
              <Label htmlFor="login-password">Password</Label>
              <Input
                id="login-password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
              />
            </div>
            <Button type="submit" loading={submitting} className="w-full mt-2" size="lg">
              Sign in
            </Button>
          </form>

          <p className="text-xs text-charcoal-soft mt-6 pt-5 border-t border-stone-border text-center">
            New to YearLens AI?{' '}
            <Link to="/register" className="text-navy font-medium hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
