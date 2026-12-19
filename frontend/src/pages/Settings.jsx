import { useEffect, useState } from "react";
import { api } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input, Label, Select, Switch } from "@/components/ui/input";

const SECRET_MASK = "********";

function Section({ title, children }) {
  return (
    <Card>
      <CardHeader><CardTitle className="text-base">{title}</CardTitle></CardHeader>
      <CardContent className="grid gap-4">{children}</CardContent>
    </Card>
  );
}

function Field({ label, hint, children }) {
  return (
    <div className="grid gap-1.5">
      <Label>{label}</Label>
      {children}
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

export default function SettingsPage() {
  const [s, setS] = useState(null);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [testMsg, setTestMsg] = useState("");

  useEffect(() => {
    api("/settings").then(setS).catch((e) => setError(e.message));
  }, []);

  if (!s) return <div className="text-muted-foreground">{error || "Yüklenir..."}</div>;

  const set = (k, v) => setS((prev) => ({ ...prev, [k]: v }));

  const save = async () => {
    setBusy(true);
    setError("");
    setSaved(false);
    try {
      await api("/settings", { method: "PUT", body: s });
      setSaved(true);
      const fresh = await api("/settings");
      setS(fresh);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const testRepo = async () => {
    setTestMsg("");
    try {
      const r = await api("/test-repo", { method: "POST" });
      setTestMsg(`Repo OK: commit ${r.commit}`);
    } catch (e) {
      setTestMsg(`Repo xətası: ${e.message}`);
    }
  };

  const testTelegram = async () => {
    setTestMsg("");
    try {
      await api("/test-telegram", { method: "POST" });
      setTestMsg("Telegram test bildirişi göndərildi");
    } catch (e) {
      setTestMsg(`Telegram xətası: ${e.message}`);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Ayarlar</h1>
        <div className="flex items-center gap-2">
          {saved && <Badge variant="success">Yadda saxlanildi</Badge>}
          <Button onClick={save} disabled={busy}>{busy ? "Saxlanılır..." : "Yadda saxla"}</Button>
        </div>
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}
      {testMsg && <p className="text-sm text-muted-foreground">{testMsg}</p>}

      <Section title="GitHub repo">
        <Field label="Repo URL">
          <Input value={s.repo_url} onChange={(e) => set("repo_url", e.target.value)} placeholder="https://github.com/user/tipi-store" />
        </Field>
        <Field label="Branch">
          <Input value={s.branch} onChange={(e) => set("branch", e.target.value)} placeholder="main" />
        </Field>
        <Field label="Personal Access Token" hint="Saxlanıldıqdan sonra heç vaxt göstərilmir. Fine-grained token: yalniz bu repo, Contents: Read and Write.">
          <Input type="password" value={s.github_token} placeholder={s.github_token ? SECRET_MASK : "ghp_..."} onChange={(e) => set("github_token", e.target.value)} />
        </Field>
        <div className="grid grid-cols-2 gap-4">
          <Field label="Git ad (commit müəllifi)">
            <Input value={s.git_author_name} onChange={(e) => set("git_author_name", e.target.value)} />
          </Field>
          <Field label="Git e-poçt">
            <Input value={s.git_author_email} onChange={(e) => set("git_author_email", e.target.value)} />
          </Field>
        </div>
        <Button variant="outline" size="sm" onClick={testRepo}>Repo bağlantısını yoxla</Button>
      </Section>

      <Section title="Yoxlama cədvəli">
        <div className="grid grid-cols-2 gap-4">
          <Field label="Cron ifadəsi (istəyə bağlı)" hint="Boş saxlasa 'Her N saat' ishleyir. Numune: 0 */12 * * *">
            <Input value={s.check_schedule_cron} onChange={(e) => set("check_schedule_cron", e.target.value)} placeholder="0 */12 * * *" />
          </Field>
          <Field label="Hər N saatda bir">
            <Input type="number" min="1" value={s.check_interval_hours} onChange={(e) => set("check_interval_hours", parseInt(e.target.value) || 12)} />
          </Field>
        </div>
        <Field label="Rejim" hint="Major yenilemeler her iki rejimde de manuel tesdiq teleb edir.">
          <Select value={s.mode} onChange={(e) => set("mode", e.target.value)}>
            <option value="approval">Təsdiq tələb olunur (defolt)</option>
            <option value="auto">Avtomatik push</option>
          </Select>
        </Field>
      </Section>

      <Section title="Docker Hub (istege bagli)" >
        <Field label="İstifadəçi adı" hint="Anonim limitlərdən qaçmaq üçün.">
          <Input value={s.docker_hub_username} onChange={(e) => set("docker_hub_username", e.target.value)} />
        </Field>
        <Field label="Token">
          <Input type="password" value={s.docker_hub_token} placeholder={s.docker_hub_token ? SECRET_MASK : "dckr_pat_..."} onChange={(e) => set("docker_hub_token", e.target.value)} />
        </Field>
      </Section>

      <Section title="Bildirişlər (Telegram)">
        <div className="flex items-center justify-between">
          <Label>Bildirişlər aktivdir</Label>
          <Switch checked={!!s.notifications_enabled} onCheckedChange={(v) => set("notifications_enabled", v)} />
        </div>
        <Field label="Bot Token">
          <Input type="password" value={s.telegram_bot_token} placeholder={s.telegram_bot_token ? SECRET_MASK : "123456:ABC-..."} onChange={(e) => set("telegram_bot_token", e.target.value)} />
        </Field>
        <Field label="Chat ID">
          <Input value={s.telegram_chat_id} onChange={(e) => set("telegram_chat_id", e.target.value)} placeholder="-100123456789" />
        </Field>
        <Button variant="outline" size="sm" onClick={testTelegram}>Test bildirişi göndər</Button>
      </Section>
    </div>
  );
}
