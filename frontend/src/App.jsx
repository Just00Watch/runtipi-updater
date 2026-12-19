import { useEffect, useState } from "react";
import { HashRouter, Routes, Route, Navigate } from "react-router-dom";
import { api } from "@/lib/utils";
import Layout from "@/components/Layout";
import Login from "@/pages/Login";
import Dashboard from "@/pages/Dashboard";
import Apps from "@/pages/Apps";
import AppDetail from "@/pages/AppDetail";
import History from "@/pages/History";
import SettingsPage from "@/pages/Settings";
import Logs from "@/pages/Logs";

export default function App() {
  const [auth, setAuth] = useState(null); // null = yoxlanilir

  useEffect(() => {
    api("/me")
      .then((d) => setAuth(d.authenticated))
      .catch(() => setAuth(false));
  }, []);

  if (auth === null) {
    return <div className="flex h-screen items-center justify-center text-muted-foreground">Yüklenir...</div>;
  }

  if (!auth) {
    return (
      <HashRouter>
        <Routes>
          <Route path="/login" element={<Login onSuccess={() => setAuth(true)} />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </HashRouter>
    );
  }

  return (
    <HashRouter>
      <Routes>
        <Route element={<Layout onLogout={() => setAuth(false)} />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/apps" element={<Apps />} />
          <Route path="/apps/:name" element={<AppDetail />} />
          <Route path="/history" element={<History />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/logs" element={<Logs />} />
        </Route>
      </Routes>
    </HashRouter>
  );
}
