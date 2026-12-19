import type { ReactNode } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ErrorBoundary } from './components/layout/ErrorBoundary';
import { AppShell } from './components/layout/AppShell';
import { LoadingState } from './components/ui/Primitives';

import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { OnboardingPage } from './pages/OnboardingPage';
import { DashboardPage } from './pages/DashboardPage';
import { DataStudioPage } from './pages/DataStudioPage';
import { AnalysisPage } from './pages/AnalysisPage';
import { TimelinePage } from './pages/TimelinePage';
import { InsightsPage } from './pages/InsightsPage';
import { InsightDetailPage } from './pages/InsightDetailPage';
import { AskYourYearPage } from './pages/AskYourYearPage';
import { RealityCheckPage } from './pages/RealityCheckPage';
import { YearAheadPage } from './pages/YearAheadPage';
import { ReportsPage } from './pages/ReportsPage';
import { SettingsPage } from './pages/SettingsPage';
import { NotFoundPage } from './pages/NotFoundPage';

function Protected({ children, bare = false }: { children: ReactNode; bare?: boolean }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center">
        <LoadingState message="Verifying session…" />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" state={{ from: location.pathname + location.search }} replace />;
  }
  return bare ? <>{children}</> : <AppShell>{children}</AppShell>;
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Protected */}
            <Route path="/onboarding" element={<Protected bare><OnboardingPage /></Protected>} />
            <Route path="/dashboard" element={<Protected><DashboardPage /></Protected>} />
            <Route path="/data-studio" element={<Protected><DataStudioPage /></Protected>} />
            <Route path="/analysis" element={<Protected><AnalysisPage /></Protected>} />
            <Route path="/timeline" element={<Protected><TimelinePage /></Protected>} />
            <Route path="/insights" element={<Protected><InsightsPage /></Protected>} />
            <Route path="/insights/:insightId" element={<Protected><InsightDetailPage /></Protected>} />
            <Route path="/ask" element={<Protected><AskYourYearPage /></Protected>} />
            <Route path="/reality-check" element={<Protected><RealityCheckPage /></Protected>} />
            <Route path="/year-ahead" element={<Protected><YearAheadPage /></Protected>} />
            <Route path="/reports" element={<Protected><ReportsPage /></Protected>} />
            <Route path="/settings" element={<Protected><SettingsPage /></Protected>} />

            {/* 404 */}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}
