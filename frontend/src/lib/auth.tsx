import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type PropsWithChildren,
} from "react";
import { api, setUnauthorizedHandler } from "./api";
import type { AuthResponse, UserSummary } from "./types";

const STORAGE_KEY = "dbo-auth";

interface AuthContextValue {
  token: string | null;
  user: UserSummary | null;
  ready: boolean;
  login: (result: AuthResponse) => void;
  logout: () => void;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: PropsWithChildren) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserSummary | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (!saved) {
        setReady(true);
        return;
      }
      const parsed = JSON.parse(saved) as { token: string; user: UserSummary };
      setToken(parsed.token);
      setUser(parsed.user);
    } catch (err) {
      console.error("Failed to load auth from localStorage:", err);
    } finally {
      setReady(true);
    }
  }, []);

  // The server rejected our token (expired after 12 hours, or the account was
  // deactivated): drop the session so RequireAuth sends the user to /login.
  const tokenRef = useRef(token);
  tokenRef.current = token;
  useEffect(() => {
    setUnauthorizedHandler((rejectedToken) => {
      // Ignore late answers to requests made with an older token.
      if (rejectedToken !== tokenRef.current) return;
      setToken(null);
      setUser(null);
      window.localStorage.removeItem(STORAGE_KEY);
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  // The stored user can be outdated (made admin since the last login): fetch it
  // again whenever the app starts with a token.
  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    api.me(token).then((me) => {
      if (cancelled) return;
      setUser(me);
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ token, user: me }));
    }).catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [token]);

  // Keep tabs in step: logging in or out in one tab applies to the others.
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.storageArea !== window.localStorage || event.key !== STORAGE_KEY) return;
      if (!event.newValue) {
        setToken(null);
        setUser(null);
        return;
      }
      try {
        const parsed = JSON.parse(event.newValue) as { token: string; user: UserSummary };
        setToken(parsed.token);
        setUser(parsed.user);
      } catch {
        setToken(null);
        setUser(null);
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const login = (result: AuthResponse) => {
    setToken(result.access_token);
    setUser(result.user);
    window.localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ token: result.access_token, user: result.user }),
    );
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    window.localStorage.removeItem(STORAGE_KEY);
  };

  const refreshMe = async () => {
    if (!token) return;
    const me = await api.me(token);
    setUser(me);
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ token, user: me }));
  };

  const value = useMemo(
    () => ({
      token,
      user,
      ready,
      login,
      logout,
      refreshMe,
    }),
    [ready, token, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}

