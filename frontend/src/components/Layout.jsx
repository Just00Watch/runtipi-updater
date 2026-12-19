import { useState } from "react";
import { Outlet, NavLink, useNavigate } from "react-router-dom";
import { LayoutDashboard, Package, History, Settings, ScrollText, Sun, Moon, LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const nav = [
  { to: "/", label: "İcmal", icon: LayoutDashboard },
  { to: "/apps", label: "Tətbiqlər", icon: Package },
  { to: "/history", label: "Tarixçə", icon: History },
  { to: "/logs", label: "Qeydlər", icon: ScrollText },
  { to: "/settings", label: "Ayarlar", icon: Settings },
];

export default function Layout({ onLogout }) {
  const navigate = useNavigate();
  const [dark, setDark] = useState(() => !document.documentElement.classList.contains("light"));

  const toggleTheme = () => {
    const isDark = document.documentElement.classList.toggle("dark");
    localStorage.setItem("tsu-theme", isDark ? "dark" : "light");
    setDark(isDark);
  };

  const logout = async () => {
    try {
      await fetch("/api/logout", { method: "POST", credentials: "include" });
    } catch (e) {}
    onLogout();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-56 shrink-0 flex-col border-r border-border bg-card">
        <div className="flex items-center gap-2 border-b border-border px-4 py-4">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary text-primary-foreground font-bold">T</div>
          <div className="text-sm font-semibold leading-tight">
            Tipi Store<br />
            <span className="text-muted-foreground text-xs font-normal">Updater</span>
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
                  isActive
                    ? "bg-accent text-accent-foreground font-medium"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                )
              }
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-border p-3 flex gap-2">
          <Button variant="ghost" size="icon" onClick={toggleTheme} title="Temani dəyiş">
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
          <Button variant="ghost" size="icon" onClick={logout} title="Çıxış">
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </aside>
      <main className="flex-1 overflow-x-hidden p-6">
        <Outlet />
      </main>
    </div>
  );
}
