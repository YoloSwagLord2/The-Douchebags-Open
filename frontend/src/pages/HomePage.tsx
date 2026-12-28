import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { startPath } from "../lib/navigation";

export function HomePage() {
  const navigate = useNavigate();
  const { token, user } = useAuth();

  useEffect(() => {
    if (!token) return;
    api.navigation(token).then((items) => {
      navigate(startPath(items, user?.role === "admin"), { replace: true });
    });
  }, [navigate, token, user?.role]);

  return <div className="loading-state">Loading your tournament deck…</div>;
}

