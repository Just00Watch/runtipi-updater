import { useEffect, useState } from "react";
import { Undo2 } from "lucide-react";
import { api } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/input";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";

const ACTION_LABEL = {
  check: "Yoxlama",
  update: "Yeniləmə",
  push: "Push",
  revert: "Revert",
};

export default function History() {
  const [rows, setRows] = useState([]);
  const [filter, setFilter] = useState("all");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);

  const load = () => api("/history?limit=500").then(setRows).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const revert = async (r) => {
    setBusy(r.id);
    setError("");
    try {
      await api(`/history/${r.id}/revert`, { method: "POST" });
      load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(null);
    }
  };

  const visible = rows.filter(
    (r) => filter === "all" || (filter === "pushed" ? r.commit_sha : r.action === filter)
  );

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Tarixçə</h1>

      <div className="flex items-center gap-2">
        <Select className="w-56" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">Bütün yazılar</option>
          <option value="pushed">Yenilniz commit/push</option>
          <option value="update">Yeniləməler</option>
          <option value="revert">Revertlər</option>
          <option value="check">Yoxlamalar</option>
        </Select>
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <Card>
        <CardContent className="pt-5">
          <Table>
            <THead>
              <TR>
                <TH>Vaxt</TH><TH>App</TH><TH>Eməliyyat</TH><TH>Köhnə</TH><TH>Yeni</TH>
                <TH>Nəticə</TH><TH>Commit</TH><TH className="text-right">Eməliyyat</TH>
              </TR>
            </THead>
            <TBody>
              {visible.map((r) => (
                <TR key={r.id}>
                  <TD className="whitespace-nowrap text-xs">{r.ts}</TD>
                  <TD>{r.app || "-"}</TD>
                  <TD>{ACTION_LABEL[r.action] || r.action}</TD>
                  <TD>{r.old || "-"}</TD>
                  <TD>{r.new || "-"}</TD>
                  <TD>
                    <Badge variant={r.result === "success" ? "success" : "destructive"}>{r.result}</Badge>
                  </TD>
                  <TD className="font-mono text-xs">{r.commit_sha || "-"}</TD>
                  <TD className="text-right">
                    {r.commit_sha && r.action !== "revert" && r.result === "success" && (
                      <Button size="sm" variant="outline" disabled={busy === r.id} onClick={() => revert(r)}>
                        <Undo2 className="h-3.5 w-3.5" /> Revert
                      </Button>
                    )}
                    {r.result === "error" && (
                      <span className="text-xs text-red-500" title={r.details}>{r.details?.slice(0, 60)}</span>
                    )}
                  </TD>
                </TR>
              ))}
              {visible.length === 0 && (
                <TR><TD colSpan="8" className="py-6 text-center text-muted-foreground">Yenizida yoxdur</TD></TR>
              )}
            </TBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
