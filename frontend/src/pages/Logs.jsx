import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const levelColor = (lv) =>
  lv === "ERROR" ? "text-red-500" : lv === "WARNING" ? "text-amber-500" : "text-foreground/80";

export default function Logs() {
  const [logs, setLogs] = useState([]);
  const [autoscroll, setAutoscroll] = useState(true);
  const box = useRef(null);

  useEffect(() => {
    api("/logs").then(setLogs).catch(() => {});
    const es = new EventSource("/api/logs/stream", { withCredentials: true });
    es.onmessage = (ev) => {
      try {
        const e = JSON.parse(ev.data);
        setLogs((prev) => [...prev.slice(-1000), e]);
      } catch (err) {}
    };
    return () => es.close();
  }, []);

  useEffect(() => {
    if (autoscroll && box.current) box.current.scrollTop = box.current.scrollHeight;
  }, [logs, autoscroll]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Qeydlər</h1>
        <div className="flex items-center gap-3">
          <Badge variant="outline">{logs.length} sətir</Badge>
          <label className="flex items-center gap-2 text-sm text-muted-foreground">
            <input type="checkbox" checked={autoscroll} onChange={(e) => setAutoscroll(e.target.checked)} />
            Avtomatik sürüşdürmə
          </label>
        </div>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-base">Canlı axın (SSE)</CardTitle></CardHeader>
        <CardContent>
          <pre ref={box} className="code-block max-h-[32rem]">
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
