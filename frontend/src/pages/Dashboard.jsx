import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { RefreshCw, Play } from "lucide-react";
import { api } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

function StatCard({ title, value, to, variant }) {
  const body = (
    <Card className="transition-colors hover:border-ring/50">
      <CardContent className="pt-5">
        <div className="text-3xl font-bold">{value ?? "-"}</div>
        <div className="mt-1 text-sm text-muted-foreground">{title}</div>
      </CardContent>
    </Card>
  );
  return to ? <Link to={to}>{body}</Link> : body;
}

export default function Dashboard() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");
  const [dryRun, setDryRun] = useState(false);
  const [logs, setLogs] = useState([]);
  const logBox = useRef(null);

  const load = () => api("/status").then(setStatus).catch((e) => setError(e.message));

  useEffect(() => {
    load();
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, []);

  // Canli log stream (SSE)
  useEffect(() => {
    const es = new EventSource("/api/logs/stream", { withCredentials: true });
    es.onmessage = (ev) => {
      try {
        const e = JSON.parse(ev.data);
        setLogs((prev) => [...prev.slice(-400), e]);
        if (logBox.current) logBox.current.scrollTop = logBox.current.scrollHeight;
      } catch (err) {}
    };
    return () => es.close();
  }, []);

  const checkNow = async () => {
    setError("");
    try {
      await api(`/check?dry_run=${dryRun}`, { method: "POST" });
      setTimeout(load, 1000);
    } catch (e) {
      setError(e.message);
    }
  };

  const levelColor = (lv) =>
    lv === "ERROR" ? "text-red-500" : lv === "WARNING" ? "text-amber-500" : "text-muted-foreground";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">İcmal</h1>
          <p className="text-sm text-muted-foreground">
            Son yoxlama: {status?.last_check || "heç vaxt"} · Növbə yoxlama: {status?.next_check || "-"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <label className="flex items-center gap-2 text-sm text-muted-foreground">
            <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} />
            Dry-run
          </label>
          <Button onClick={checkNow} disabled={status?.checking}>
            {status?.checking ? (
              <>
                <RefreshCw className="h-4 w-4 animate-spin" /> Yoxlanır...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" /> İndi yoxla
              </>
            )}
          </Button>
        </div>
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <StatCard title="Cəmi tətbiq" value={status?.total_apps} to="/apps" />
        <StatCard title="Güncəldir" value={status?.up_to_date} to="/apps" />
        <StatCard title="Yeniləmə var" value={status?.updates_available} to="/apps" />
        <StatCard title="İzlənə bilməz" value={status?.not_trackable} to="/apps" />
        <StatCard title="Xətalar" value={status?.errors} to="/apps" />
      </div>

      <div className="flex items-center gap-3">
        <Badge variant={status?.mode === "auto" ? "success" : "secondary"}>
          {status?.mode === "auto" ? "Avtomatik push" : "Təsdiq tələb olunur"}
        </Badge>
        {status?.checking && <Badge variant="warning">Yoxlama işləyir</Badge>}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Canlı qeydlər</CardTitle>
        </CardHeader>
        <CardContent>
          <pre ref={logBox} className="code-block max-h-96 space-y-0.5">
            {logs.length === 0 && <span className="text-muted-foreground">Qeyd gözlənilir...</span>}
            {logs.map((e) => (
              <div key={e.i}>
                <span className="text-muted-foreground/70">{e.ts}</span>{" "}
                <span className={levelColor(e.level)}>[{e.level}]</span> {e.msg}
              </div>
            ))}
          </pre>
        </CardContent>
      </Card>
    </div>
  );
}
