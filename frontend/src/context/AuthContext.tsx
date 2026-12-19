import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { apiRequest, setCsrfToken, setUnauthorizedHandler } from '../api/client';
import type { AuthResponse, UserSummary, WorkspaceBrief } from '../api/types';

interface AuthContextValue {
  user: UserSummary | null;
  workspaces: WorkspaceBrief[];
  activeWorkspace: WorkspaceBrief | null;
  targetYear: number;
  loading: boolean;
  setActiveWorkspaceId: (id: string) => void;
  setTargetYear: (year: number) => void;
  refreshSession: () => Promise<AuthResponse | null>;
  login: (email: string, password: string) => Promise<AuthResponse>;
  register: (email: string, password: string, fullName: string) => Promise<AuthResponse>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserSummary | null>(null);
  const [workspaces, setWorkspaces] = useState<WorkspaceBrief[]>([]);
  const [activeWorkspaceId, setActiveWorkspaceIdState] = useState<string | null>(null);
  const [targetYear, setTargetYear] = useState<number>(2025);
  const [loading, setLoading] = useState<boolean>(true);

  const applyAuth = useCallback((data: AuthResponse) => {
    setCsrfToken(data.csrf_token);
    setUser(data.user);
    setWorkspaces(data.workspaces);
    setActiveWorkspaceIdState((prev) => {
      if (prev && data.workspaces.some((w) => w.id === prev)) {
        return prev;
      }
      const next = data.default_workspace_id || data.workspaces[0]?.id || null;
      const ws = data.workspaces.find((w) => w.id === next);
      if (ws) setTargetYear(ws.default_year);
      return next;
    });
  }, []);

  const clearAuth = useCallback(() => {
    setCsrfToken(null);
    setUser(null);
    setWorkspaces([]);
    setActiveWorkspaceIdState(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(clearAuth);
    return () => setUnauthorizedHandler(null);
  }, [clearAuth]);

  const refreshSession = useCallback(async (): Promise<AuthResponse | null> => {
    try {
      const data = await apiRequest<AuthResponse>('/api/v1/auth/me', {
        skipUnauthorizedCallback: true,
      });
      applyAuth(data);
      return data;
    } catch {
      clearAuth();
      return null;
    } finally {
      setLoading(false);
    }
  }, [applyAuth, clearAuth]);

  useEffect(() => {
    void refreshSession();
  }, [refreshSession]);

  const setActiveWorkspaceId = useCallback(
    (id: string) => {
      setActiveWorkspaceIdState(id);
      const ws = workspaces.find((w) => w.id === id);
      if (ws) setTargetYear(ws.default_year);
    },
    [workspaces],
  );

  const login = useCallback(
    async (email: string, password: string) => {
      const data = await apiRequest<AuthResponse>('/api/v1/auth/login', {
        method: 'POST',
        body: { email, password },
        skipUnauthorizedCallback: true,
      });
      applyAuth(data);
      return data;
    },
    [applyAuth],
  );

  const register = useCallback(
    async (email: string, password: string, fullName: string) => {
      const data = await apiRequest<AuthResponse>('/api/v1/auth/register', {
        method: 'POST',
        body: { email, password, full_name: fullName },
        skipUnauthorizedCallback: true,
      });
      applyAuth(data);
      return data;
    },
    [applyAuth],
  );

  const logout = useCallback(async () => {
    try {
      await apiRequest('/api/v1/auth/logout', { method: 'POST', skipUnauthorizedCallback: true });
    } finally {
      clearAuth();
    }
  }, [clearAuth]);

  const activeWorkspace = useMemo(
    () => workspaces.find((w) => w.id === activeWorkspaceId) || workspaces[0] || null,
    [workspaces, activeWorkspaceId],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      workspaces,
      activeWorkspace,
      targetYear,
      loading,
      setActiveWorkspaceId,
      setTargetYear,
      refreshSession,
      login,
      register,
      logout,
    }),
    [user, workspaces, activeWorkspace, targetYear, loading, setActiveWorkspaceId, refreshSession, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
