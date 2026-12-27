
import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Boxes,
  ChartNoAxesCombined,
  Code2,
  FileText,
  GitBranch,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  X,
  Moon,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";

const navigation = [
  { label: "Overview", path: "/dashboard", icon: LayoutDashboard },
  { label: "Projects", path: "/projects", icon: Boxes },
  { label: "Documentation", path: "/documentation", icon: FileText },
  { label: "Performance", path: "/performance", icon: ChartNoAxesCombined },
  { label: "GitHub", path: "/github", icon: GitBranch },
  { label: "Help", path: "/help", icon: LifeBuoy },
];

function getSavedTheme() {
  try {
    return localStorage.getItem("syncode-theme") === "dark";
  } catch {
    return false;
  }
}

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [darkMode, setDarkMode] = useState(getSavedTheme);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  useEffect(() => {
    const theme = darkMode ? "dark" : "light";

    document.documentElement.dataset.theme = theme;

    try {
      localStorage.setItem("syncode-theme", theme);
    } catch {
      // Theme remains active for the current session.
    }
  }, [darkMode]);

  function handleLogout() {
    logout();
    navigate("/login");
  }

  function toggleTheme() {
    setDarkMode((current) => !current);
  }

  const username = user?.username || "User";
  const initials = username.charAt(0).toUpperCase();

  const theme = darkMode
    ? {
        page: "bg-[#17201D] text-[#EDF4F0]",
        sidebar: "bg-[#1D2925] border-[#34463E]",
        header: "bg-[#1D2925]/95 border-[#34463E]",
        heading: "text-[#EDF4F0]",
        muted: "text-[#B1C1B9]",
        subtle: "text-[#91A69A]",
        card: "bg-[#263630] border-[#3B5147]",
        hover: "hover:bg-[#30443A]",
        active: "bg-[#285B4C] text-[#C5E9D8] ring-[#4A8D76]/40",
        activeIcon: "text-[#A9D9C3]",
        inactive:
          "text-[#B1C1B9] hover:bg-[#30443A] hover:text-white",
        icon: "text-[#91A69A]",
        button:
          "border-[#496458] bg-[#293C34] text-[#D1E9DC] hover:bg-[#354D42]",
        status:
          "border-[#496458] bg-[#293C34] text-[#D1E9DC]",
        divider: "border-[#34463E]",
        brand:
          "bg-gradient-to-br from-[#40A98E] to-[#167B68]",
        avatar: "bg-[#345D4D] text-[#D1E9DC]",
        indicator: "bg-[#58B99B]",
        logout:
          "border-red-400/30 bg-red-500/10 text-red-300 hover:bg-red-500/20",
      }
    : {
        page: "bg-[#F5F5F0] text-[#26332F]",
        sidebar: "bg-[#FDFDF9] border-[#E3E8E1]",
        header: "bg-[#FDFDF9]/95 border-[#E3E8E1]",
        heading: "text-[#26332F]",
        muted: "text-[#69756F]",
        subtle: "text-[#839088]",
        card: "bg-white border-[#E5E9E3]",
        hover: "hover:bg-[#EDF4EF]",
        active:
          "bg-[#DCEDE4] text-[#176B58] ring-[#B8D8C7]/70",
        activeIcon: "text-[#168C78]",
        inactive:
          "text-[#66736C] hover:bg-[#EDF4EF] hover:text-[#176B58]",
        icon: "text-[#82948A]",
        button:
          "border-[#DCE5DE] bg-white text-[#286B59] hover:bg-[#EDF4EF]",
        status:
          "border-[#CFE1D6] bg-[#EAF3ED] text-[#286B59]",
        divider: "border-[#E3E8E1]",
        brand:
          "bg-gradient-to-br from-[#38A58C] to-[#137966]",
        avatar: "bg-[#DCEDE4] text-[#176B58]",
        indicator: "bg-[#168C78]",
        logout:
          "border-red-200 bg-red-50 text-red-600 hover:bg-red-100",
      };

  return (
    <div className={`min-h-screen md:flex ${theme.page}`}>
      {/* Mobile navigation button */}
      <button
        type="button"
        onClick={() => setMobileSidebarOpen((open) => !open)}
        aria-label={
          mobileSidebarOpen ? "Close navigation" : "Open navigation"
        }
        className={`fixed left-4 top-4 z-40 flex h-10 w-10 items-center justify-center rounded-xl border md:hidden ${theme.button}`}
      >
        {mobileSidebarOpen ? <X size={19} /> : <Menu size={19} />}
      </button>

      {/* Sidebar */}
      <aside
        className={`${
          mobileSidebarOpen
            ? "fixed inset-y-0 left-0 flex"
            : "hidden md:flex"
        } z-30 flex-col border-r ${theme.sidebar} md:fixed md:inset-y-0 md:left-0 md:border-b-0 ${
          sidebarCollapsed ? "md:w-[76px]" : "md:w-64"
        } w-72`}
      >
        {/* Brand */}
        <div
          className={`flex h-[76px] shrink-0 items-center gap-3 border-b px-6 ${theme.divider}`}
        >
          <div
            className={`flex h-11 w-11 items-center justify-center rounded-2xl ${theme.brand} text-white shadow-lg shadow-emerald-950/10`}
          >
            <Code2 size={23} strokeWidth={2.4} />
          </div>

          {!sidebarCollapsed && (
            <div>
              <h1 className={`text-xl font-extrabold tracking-tight ${theme.heading}`}>
                SynCode
              </h1>
              <p className={`text-[11px] font-medium tracking-wide ${theme.subtle}`}>
                REPOSITORY INTELLIGENCE
              </p>
            </div>
          )}
        </div>

        {/* Navigation */}
        <nav
          className={`flex flex-1 flex-col gap-2 overflow-y-auto p-3 md:p-4 ${
            sidebarCollapsed ? "items-center" : ""
          }`}
        >
          <p
            className={`hidden px-3 pb-3 pt-2 text-[11px] font-bold uppercase tracking-[0.16em] md:block ${theme.subtle} ${
              sidebarCollapsed ? "md:hidden" : ""
            }`}
          >
            Workspace
          </p>

          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileSidebarOpen(false)}
                title={sidebarCollapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `group flex w-full shrink-0 items-center gap-3 rounded-xl px-3.5 py-3 text-sm font-semibold transition-all duration-200 ${
                    sidebarCollapsed ? "md:justify-center md:px-2" : ""
                  } ${
                    isActive
                      ? `ring-1 ${theme.active}`
                      : theme.inactive
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      size={19}
                      strokeWidth={isActive ? 2.3 : 1.9}
                      className={
                        isActive ? theme.activeIcon : theme.icon
                      }
                    />

                    {!sidebarCollapsed && <span>{item.label}</span>}

                    {isActive && (
                      <span
                        className={`ml-auto hidden h-1.5 w-1.5 rounded-full md:block ${theme.indicator}`}
                      />
                    )}
                  </>
                )}
              </NavLink>
            );
          })}

          <div className="hidden flex-1 md:block" />

          {/* Account */}
          <div className={`hidden border-t pt-5 md:block ${theme.divider}`}>
            <div className={`mb-4 flex items-center gap-3 px-3 ${theme.muted}`}>
              <Settings size={17} />

              {!sidebarCollapsed && (
                <span className="text-xs font-semibold uppercase tracking-wider">
                  Account
                </span>
              )}
            </div>

            {!sidebarCollapsed && (
              <div className={`rounded-2xl border p-3 ${theme.card}`}>
                <div className="flex items-center gap-3">
                  <div
                    className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-sm font-bold ${theme.avatar}`}
                  >
                    {initials}
                  </div>

                  <div className="min-w-0 flex-1">
                    <p className={`truncate text-sm font-semibold ${theme.heading}`}>
                      {username}
                    </p>

                    <p className={`truncate text-xs ${theme.subtle}`}>
                      {user?.email || ""}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleLogout}
                  className={`mt-3 flex w-full items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${theme.logout}`}
                >
                  <LogOut size={15} />
                  Log out
                </button>
              </div>
            )}
          </div>
        </nav>

        {/* Sidebar collapse control */}
        <div className={`hidden border-t p-3 md:block ${theme.divider}`}>
          <button
            type="button"
            onClick={() => setSidebarCollapsed((collapsed) => !collapsed)}
            aria-label={
              sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"
            }
            title={
              sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"
            }
            className={`flex w-full items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold ${theme.button}`}
          >
            {sidebarCollapsed ? (
              <PanelLeftOpen size={17} />
            ) : (
              <>
                <PanelLeftClose size={17} />
                Close sidebar
              </>
            )}
          </button>
        </div>

        {/* Mobile account */}
        <div
          className={`flex items-center justify-between border-t px-4 py-3 md:hidden ${theme.divider}`}
        >
          <div className="flex min-w-0 items-center gap-2">
            <div
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-bold ${theme.avatar}`}
            >
              {initials}
            </div>

            <span className={`truncate text-xs font-semibold ${theme.heading}`}>
              {username}
            </span>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className={`flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold ${theme.logout}`}
          >
            <LogOut size={15} />
            Log out
          </button>
        </div>
      </aside>

      {/* Main workspace */}
      <main
        className={`min-w-0 flex-1 ${
          sidebarCollapsed ? "md:ml-[76px]" : "md:ml-64"
        } ${theme.page}`}
      >
        {/* Header */}
        <header
          className={`sticky top-0 z-10 flex h-[68px] items-center justify-between border-b px-5 backdrop-blur-xl md:px-8 ${theme.header}`}
        >
          <div className="pl-12 md:pl-0">
            <p className={`text-sm font-bold ${theme.heading}`}>
              Your workspace
            </p>

            <p className={`hidden text-xs sm:block ${theme.muted}`}>
              Everything about your repository, in one place.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={
                darkMode ? "Switch to light mode" : "Switch to dark mode"
              }
              title={
                darkMode ? "Switch to light mode" : "Switch to dark mode"
              }
              className={`flex h-10 w-10 items-center justify-center rounded-xl border transition ${theme.button}`}
            >
              {darkMode ? <Sun size={18} /> : <Moon size={18} />}
            </button>

            <div
              className={`hidden items-center gap-2 rounded-full border px-3 py-2 sm:flex ${theme.status}`}
            >
              <ShieldCheck size={15} />

              <span className="text-xs font-semibold">
                SynCode workspace
              </span>
            </div>
          </div>
        </header>

        {/* Page content */}
        <div className="mx-auto min-h-[calc(100vh-68px)] max-w-[1500px] p-5 md:p-8">
          <Outlet />

          <footer
            className={`mt-12 flex flex-col items-center justify-between gap-2 border-t py-5 text-xs sm:flex-row ${theme.divider} ${theme.subtle}`}
          >
            <p>
              © {new Date().getFullYear()} SynCode. All rights reserved.
            </p>

            <p className="flex items-center gap-1.5">
              <Sparkles size={13} className="text-[#168C78]" />
              Built for smarter repository development
            </p>
          </footer>
        </div>
      </main>
    </div>
  );
}
