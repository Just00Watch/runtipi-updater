import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { api } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input, Label, Select, Switch } from "@/components/ui/input";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";

const TYPE_VARIANT = { patch: "success", minor: "default", major: "destructive" };

export default function AppDetail() {
  const { name } = useParams();
  const [app, setApp] = useState(null);
  const [diff, setDiff] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState(null);

  useEffect(() => {
    api(`/apps/${name}`)
      .then((a) => {
        setApp(a);
        setForm({
          tracked: !!a.tracked,
          mode: a.mode || "auto",
          update_all_services: !!a.update_all_services,
          pinned_version: a.pinned_version || "",
          ignored_services: Array.isArray(a.ignored_services) ? a.ignored_services : [],
        });
      })
      .catch((e) => setError(e.message));
    api(`/history?limit=500`)
      .then((h) => setHistory(h.filter((r) => r.app === name)))
      .catch(() => {});
  }, [name]);

  const loadDiff = async () => {
    setError("");
    try {
      setDiff(await api(`/apps/${name}/diff`));
    } catch (e) {
      setError(e.message);
    }
  };

  const saveSettings = async () => {
    setBusy(true);
    setError("");
    try {
      await api(`/apps/${name}`, {
        method: "PUT",
        body: { ...form, pinned_version: form.pinned_version || null },
      });
      const a = await api(`/apps/${name}`);
      setApp(a);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const updateNow = async () => {
    setBusy(true);
    setError("");
    try {
      await api(`/apps/${name}/update`, { method: "POST", body: {} });
      const a = await api(`/apps/${name}`);
      setApp(a);
      loadDiff();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const toggleIgnored = (svc) => {
    const cur = form.ignored_services;
    setForm({
      ...form,
      ignored_services: cur.includes(svc) ? cur.filter((s) => s !== svc) : [...cur, svc],
    });
  };

  if (!app) return <div className="text-muted-foreground">{error || "Yüklenir..."}</div>;

  const services = app.services || {};

  return (
    <div className="space-y-6">
      <div>
        <Link to="/apps" className="mb-2 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
          <ArrowLeft className="h-4 w-4" /> Tətbiqlər
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold">{app.name}</h1>
          <Badge variant="secondary">tipi v{app.tipi_version ?? 0}</Badge>
          {app.update_type && <Badge variant={TYPE_VARIANT[app.update_type]}>{app.update_type} yenileme</Badge>}
          {app.pinned_version && <Badge variant="outline">pin: {app.pinned_version}</Badge>}
          {app.changelog_url && (
            <a href={app.changelog_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm text-primary hover:underline">
              Changelog <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Cari: {app.version || "?"} {app.latest_version && <>· Ən yeni: {app.latest_version}</>}
          {app.error && <span className="text-red-500"> · {app.error}</span>}
        </p>
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <Card>
        <CardHeader className="flex-row items-center justify-between">
          <CardTitle className="text-base">Fərq (cari vs {app.latest_version || "yoxdur"})</CardTitle>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={loadDiff} disabled={!app.latest_version}>
              Fərq goster
            </Button>
            <Button size="sm" onClick={updateNow} disabled={!app.latest_version || busy}>
              {busy ? "İşlənir..." : "Yenile"}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {diff ? (
            <div className="grid gap-3 lg:grid-cols-2">
              <div>
                <div className="mb-1 text-xs text-muted-foreground">Mövcud compose</div>
                <pre className="code-block max-h-96">{diff.compose_old}</pre>
              </div>
              <div>
                <div className="mb-1 text-xs text-muted-foreground">Yeni compose ({diff.target})</div>
                <pre className="code-block max-h-96">{diff.compose_new}</pre>
              </div>
              <div className="lg:col-span-2">
                <div className="mb-1 text-xs text-muted-foreground">config.json dəyişiklikləri</div>
                <Table>
                  <THead>
                    <TR><TH>Sahe</TH><TH>Köhnə</TH><TH>Yeni</TH></TR>
                  </THead>
                  <TBody>
                    {diff.config_changes.map((c) => (
                      <TR key={c.field}><TD>{c.field}</TD><TD>{c.old}</TD><TD>{c.new}</TD></TR>
                    ))}
                  </TBody>
                </Table>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              Fərqi gormek ucun "Fərq goster" düyməsini basın.
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base">Servislər</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <THead>
              <TR><TH>Servis</TH><TH>Sekil</TH><TH>Cari tag</TH><TH>Ən yeni tag</TH><TH>Növ</TH><TH>Ignore</TH></TR>
            </THead>
            <TBody>
              {Object.values(services).map((s) => (
                <TR key={s.service}>
                  <TD className="font-medium">{s.service}</TD>
                  <TD className="font-mono text-xs">{s.image}</TD>
                  <TD>{s.current_tag || "-"}</TD>
                  <TD>{s.latest_tag || "-"}</TD>
                  <TD>{s.update_type && <Badge variant={TYPE_VARIANT[s.update_type]}>{s.update_type}</Badge>}</TD>
                  <TD>
                    <Switch
                      checked={form?.ignored_services?.includes(s.service)}
                      onCheckedChange={() => toggleIgnored(s.service)}
                    />
                  </TD>
                  <TD className="hidden"></TD>
                </TR>
              ))}
              {Object.keys(services).length === 0 && (
                <TR><TD colSpan="6" className="py-4 text-center text-muted-foreground">Servis məlumatı yoxdur</TD></TR>
              )}
            </TBody>
          </Table>
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle className="text-base">App parametrləri</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            {form && (
              <>
                <div className="flex items-center justify-between">
                  <Label>İzləmə (tracking)</Label>
                  <Switch checked={form.tracked} onCheckedChange={(v) => setForm({ ...form, tracked: v })} />
                </div>
                <div className="flex items-center justify-between">
                  <Label>Digər servisleri də yenilə</Label>
                  <Switch checked={form.update_all_services} onCheckedChange={(v) => setForm({ ...form, update_all_services: v })} />
                </div>
                <div className="space-y-1.5">
                  <Label>Rejim</Label>
                  <Select value={form.mode} onChange={(e) => setForm({ ...form, mode: e.target.value })}>
                    <option value="auto">Avtomatik (rejim auto-dursa push edilir)</option>
                    <option value="manual">Manual təsdiq</option>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Pin versiyası (boş = pin yoxdur)</Label>
                  <Input value={form.pinned_version} onChange={(e) => setForm({ ...form, pinned_version: e.target.value })} />
                </div>
                <Button onClick={saveSettings} disabled={busy}>Yadda saxla</Button>
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="text-base">Bu tətbiqin tarixçəsi</CardTitle></CardHeader>
          <CardContent>
            <Table>
              <THead><TR><TH>Vaxt</TH><TH>Eməliyyat</TH><TH>Köhnə</TH><TH>Yeni</TH><TH>Nəticə</TH></TR></THead>
              <TBody>
                {history.slice(0, 20).map((h) => (
                  <TR key={h.id}>
                    <TD className="whitespace-nowrap text-xs">{h.ts}</TD>
                    <TD>{h.action}</TD>
                    <TD>{h.old || "-"}</TD>
                    <TD>{h.new || "-"}</TD>
                    <TD>
                      <Badge variant={h.result === "success" ? "success" : "destructive"}>{h.result}</Badge>
                    </TD>
                  </TR>
                ))}
                {history.length === 0 && (
                  <TR><TD colSpan="5" className="py-4 text-center text-muted-foreground">Yenizida yoxdur</TD></TR>
                )}
              </TBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
