import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Search, ExternalLink } from "lucide-react";
import { api } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input, Select } from "@/components/ui/input";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";
import { Dialog } from "@/components/ui/dialog";

const STATUS_LABEL = {
  ok: "Güncəldir",
  update_available: "Yeniləmə var",
  not_trackable: "İzlənə bilməz",
  error: "Xəta",
};
const STATUS_VARIANT = {
  ok: "success",
  update_available: "warning",
  not_trackable: "outline",
  error: "destructive",
};
const TYPE_VARIANT = { patch: "success", minor: "default", major: "destructive" };

export default function Apps() {
  const [apps, setApps] = useState([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [error, setError] = useState("");
  const [pinTarget, setPinTarget] = useState(null);
  const [pinVersion, setPinVersion] = useState("");
  const [busy, setBusy] = useState("");

  const load = () => {
    const params = new URLSearchParams({ search, status });
    api(`/apps?${params}`).then(setApps).catch((e) => setError(e.message));
  };

  useEffect(load, [search, status]);

  const act = async (name, fn) => {
    setBusy(name);
    setError("");
    try {
      await fn();
      load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy("");
    }
  };

  const updateNow = (a) =>
    act(a.name, () => api(`/apps/${a.name}/update`, { method: "POST", body: {} }));

  const toggleIgnore = (a) =>
    act(a.name, () =>
      api(`/apps/${a.name}`, { method: "PUT", body: { tracked: !a.tracked } })
    );

  const savePin = () => {
    const a = pinTarget;
    setPinTarget(null);
    act(a.name, () =>
      api(`/apps/${a.name}`, {
        method: "PUT",
        body: { pinned_version: pinVersion || null },
      })
    );
  };

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Tətbiqlər</h1>

      <div className="flex flex-wrap gap-2">
        <div className="relative w-64">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            className="pl-8"
            placeholder="Ad ilə axtar..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select className="w-48" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="all">Bütün statuslar</option>
          <option value="ok">Güncəldir</option>
          <option value="update_available">Yeniləmə var</option>
          <option value="not_trackable">İzlənə bilməz</option>
          <option value="error">Xəta</option>
        </Select>
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <Card>
        <CardContent className="pt-5">
          <Table>
            <THead>
              <TR className="border-b">
                <TH>Ad</TH>
                <TH>Cari versiya</TH>
                <TH>Ən yeni</TH>
                <TH>Növ</TH>
                <TH>Statu</TH>
                <TH>Pin</TH>
                <TH className="text-right">Eməliyyatlar</TH>
              </TR>
            </THead>
            <TBody>
              {apps.map((a) => (
                <TR key={a.name}>
                  <TD className="font-medium">
                    <Link className="hover:underline" to={`/apps/${a.name}`}>{a.name}</Link>
                    {a.changelog_url && (
                      <a href={a.changelog_url} target="_blank" rel="noreferrer" className="ml-2 text-muted-foreground hover:text-foreground">
                        <ExternalLink className="inline h-3 w-3" />
                      </a>
                    )}
                  </TD>
                  <TD>{a.version || "-"}</TD>
                  <TD>{a.latest_version || "-"}</TD>
                  <TD>
                    {a.update_type && <Badge variant={TYPE_VARIANT[a.update_type]}>{a.update_type}</Badge>}
                  </TD>
                  <TD>
                    <Badge variant={STATUS_VARIANT[a.status] || "outline"}>
                      {STATUS_LABEL[a.status] || a.status}
                    </Badge>
                    {!a.tracked && (
                      <Badge
                        variant="outline"
                        className="ml-1 cursor-help"
                        title="İzlənmir: bu tətbiq üçün yeni versiyalar yoxlanılır, lakin yeniləmə avtomatik tətbiq olunmur və heç bir dəyişiklik push olunmur."
                      >
                        izlənmir
                      </Badge>
                    )}
                  </TD>
                  <TD className="text-xs text-muted-foreground">{a.pinned_version || "-"}</TD>
                  <TD className="text-right">
                    <div className="flex justify-end gap-1.5">
                      <Button
                        size="sm"
                        disabled={!a.latest_version || busy === a.name}
                        onClick={() => updateNow(a)}
                      >
                        Yenile
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={busy === a.name}
                        onClick={() => {
                          setPinVersion(a.pinned_version || a.version || "");
                          setPinTarget(a);
                        }}
                      >
                        {a.pinned_version ? "Pin dəyiş" : "Pin"}
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        disabled={busy === a.name}
                        title={a.tracked ? "Bu tətbiqi izləməni dayandır (nəzərə alma)" : "İzləməni yenidən aktivləşdir"}
                        onClick={() => toggleIgnore(a)}
                      >
                        {a.tracked ? "Ignore et" : "Nəzərə alma"}
                      </Button>
                    </div>
                  </TD>
                </TR>
              ))}
              {apps.length === 0 && (
                <TR>
                  <TD colSpan="7" className="py-6 text-center text-muted-foreground">
                    Tətbiq tapılmadı. Evvelce "İndi yoxla" ishledin.
                  </TD>
                </TR>
              )}
            </TBody>
          </Table>
        </CardContent>
      </Card>

      <Dialog
        open={!!pinTarget}
        onClose={() => setPinTarget(null)}
        title={`Versiyanı bərkit: ${pinTarget?.name || ""}`}
        footer={
          <>
            <Button variant="outline" onClick={() => setPinTarget(null)}>Ləğv et</Button>
            <Button onClick={savePin}>Yadda saxla</Button>
          </>
        }
      >
        <p className="text-sm text-muted-foreground">
          Bərkitilmiş versiya təyin edilsə, bu tətbiqin yeniləmələri avtomatik tətbiq olunmur.
          Sahəni boş saxlasanız pin götürülür.
        </p>
        <Input value={pinVersion} onChange={(e) => setPinVersion(e.target.value)} placeholder="mes: 1.2.3" />
      </Dialog>
    </div>
  );
}
