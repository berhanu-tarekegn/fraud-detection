import { useState } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  LayoutDashboard,
  Database,
  FileText,
  Play,
  AlertTriangle,
  Briefcase,
  CheckCircle,
  Shield,
  Search,
  BarChart3,
  Users,
  LogOut,
  Menu,
  X,
  Code,
  Brain,
} from 'lucide-react';

type UserRole = 'analyst' | 'super_admin';

type NavItem = {
  path: string;
  label: string;
  icon: typeof LayoutDashboard;
  roles?: UserRole[];
};

const navItems: NavItem[] = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['analyst', 'super_admin'] },
  { path: '/providers', label: 'Providers', icon: Database, roles: ['super_admin'] },
  { path: '/rules', label: 'Rules', icon: FileText, roles: ['super_admin'] },
  { path: '/custom-rules', label: 'Custom Rules', icon: Code, roles: ['super_admin'] },
  { path: '/evaluate', label: 'Fraud Check', icon: Play, roles: ['super_admin'] },
  { path: '/alerts', label: 'Alerts', icon: AlertTriangle, roles: ['super_admin'] },
  { path: '/cases', label: 'Cases', icon: Briefcase, roles: ['analyst', 'super_admin'] },
  { path: '/ml-models', label: 'ML Models', icon: Brain, roles: ['super_admin'] },
  // { path: '/dispositions', label: 'Dispositions', icon: CheckCircle },
  // { path: '/watchlists', label: 'Watchlists', icon: Shield },
  // { path: '/investigation', label: 'Investigation', icon: Search },
  // { path: '/metrics', label: 'Metrics', icon: BarChart3 },
  { path: '/users', label: 'Users', icon: Users, roles: ['super_admin'] },
];

export const Layout = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  const normalizedRole = (user?.role?.toLowerCase() as UserRole) || 'super_admin';
  const filteredNavItems = navItems.filter((item) => !item.roles || item.roles.includes(normalizedRole));

  return (
    <TooltipProvider delayDuration={0}>
      <div className="flex min-h-screen w-full bg-background">
        {/* Sidebar */}
        <aside
          className={`fixed left-0 top-0 z-40 h-screen border-r border-border bg-card transition-all duration-300 ${
            sidebarOpen ? 'w-64' : 'w-20'
          }`}
        >
          <div className="flex h-16 items-center justify-between px-4 border-b border-border">
            {sidebarOpen ? (
              <>
                <div className="flex items-center gap-2">
                  <Shield className="h-6 w-6 text-primary" />
                  <span className="font-bold text-lg bg-gradient-primary bg-clip-text text-transparent">
                    FraudGuard
                  </span>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setSidebarOpen(false)}
                >
                  <X className="h-5 w-5" />
                </Button>
              </>
            ) : (
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setSidebarOpen(true)}
                className="w-full"
              >
                <Menu className="h-5 w-5" />
              </Button>
            )}
          </div>

          <nav className="p-4 space-y-2">
            {filteredNavItems.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path;

              return (
                <Tooltip key={item.path}>
                  <TooltipTrigger asChild>
                    <Link to={item.path}>
                      <Button
                        variant={isActive ? 'default' : 'ghost'}
                        className={`w-full justify-start gap-3 ${
                          !sidebarOpen && 'justify-center'
                        } ${isActive && 'bg-gradient-primary'}`}
                      >
                        <Icon className="h-5 w-5" />
                        {sidebarOpen && <span>{item.label}</span>}
                      </Button>
                    </Link>
                  </TooltipTrigger>
                  {!sidebarOpen && (
                    <TooltipContent side="right">
                      <p>{item.label}</p>
                    </TooltipContent>
                  )}
                </Tooltip>
              );
            })}
          </nav>

        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-border">
          <div className={`flex items-center gap-3 mb-3 ${!sidebarOpen && 'justify-center'}`}>
            <div className="h-10 w-10 rounded-full bg-gradient-primary flex items-center justify-center text-sm font-bold">
              {user?.full_name?.charAt(0) || 'U'}
            </div>
            {sidebarOpen && (
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{user?.full_name}</p>
                <p className="text-xs text-muted-foreground truncate">{user?.role}</p>
              </div>
            )}
          </div>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="outline"
                onClick={handleLogout}
                className={`w-full gap-2 ${!sidebarOpen && 'justify-center'}`}
              >
                <LogOut className="h-4 w-4" />
                {sidebarOpen && <span>Logout</span>}
              </Button>
            </TooltipTrigger>
            {!sidebarOpen && (
              <TooltipContent side="right">
                <p>Logout</p>
              </TooltipContent>
            )}
          </Tooltip>
        </div>
      </aside>

      {/* Main Content */}
      <main
        className={`flex-1 transition-all duration-300 ${
          sidebarOpen ? 'ml-64' : 'ml-20'
        }`}
      >
        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
    </TooltipProvider>
  );
};
