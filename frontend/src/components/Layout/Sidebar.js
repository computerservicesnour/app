import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { useTheme } from '../../contexts/ThemeContext';
import {
  LayoutDashboard,
  Wallet,
  Package,
  ShoppingCart,
  Calculator,
  Users,
  Clock,
  Receipt,
  Settings,
  LogOut,
  Sun,
  Moon,
  FileText,
  Database
} from 'lucide-react';
import { Button } from '../ui/button';
import { ScrollArea } from '../ui/scroll-area';
import { Separator } from '../ui/separator';

const menuItems = [
  { path: '/dashboard', icon: LayoutDashboard, label: 'داشبورد' },
  { path: '/petty-cash', icon: Wallet, label: 'تنخواه' },
  { path: '/inventory', icon: Package, label: 'انبارداری' },
  { path: '/store', icon: ShoppingCart, label: 'حسابداری فروشگاهی' },
  { path: '/personal', icon: Calculator, label: 'حسابداری شخصی' },
  { path: '/attendance', icon: Clock, label: 'حضور و غیاب' },
  { path: '/payroll', icon: Receipt, label: 'حقوق و دستمزد' },
  { path: '/personnel', icon: Users, label: 'پرسنل' },
  { path: '/moudian', icon: FileText, label: 'سامانه مودیان' },
  { path: '/settings', icon: Settings, label: 'تنظیمات' },
  { path: '/backup', icon: Database, label: 'پشتیبان‌گیری' },
];

const Sidebar = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <aside className="fixed top-0 end-0 h-screen w-64 bg-card border-s border-border flex flex-col z-40">
      {/* Logo */}
      <div className="p-6 border-b border-border">
        <h1 className="text-2xl font-bold text-primary display-font">سینا حساب</h1>
        <p className="text-sm text-muted-foreground mt-1">نرم‌افزار حسابداری</p>
      </div>

      {/* Navigation */}
      <ScrollArea className="flex-1 px-3 py-4">
        <nav className="space-y-1">
          {menuItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `sidebar-item ${isActive ? 'active' : 'text-muted-foreground hover:text-foreground'}`
              }
              data-testid={`nav-${item.path.slice(1)}`}
            >
              <item.icon className="w-5 h-5" />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </ScrollArea>

      {/* Footer */}
      <div className="p-4 border-t border-border space-y-3">
        {/* Theme Toggle */}
        <Button
          variant="ghost"
          className="w-full justify-start gap-3"
          onClick={toggleTheme}
          data-testid="theme-toggle"
        >
          {theme === 'dark' ? (
            <><Sun className="w-5 h-5" /> حالت روشن</>
          ) : (
            <><Moon className="w-5 h-5" /> حالت تاریک</>
          )}
        </Button>

        <Separator />

        {/* User Info */}
        <div className="flex items-center gap-3 px-2">
          <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center">
            <span className="text-primary font-bold">{user?.name?.[0] || 'ک'}</span>
          </div>
          <div className="flex-1 min-w-0">
            <p className="font-medium truncate">{user?.name || 'کاربر'}</p>
            <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
          </div>
        </div>

        {/* Logout */}
        <Button
          variant="ghost"
          className="w-full justify-start gap-3 text-destructive hover:text-destructive hover:bg-destructive/10"
          onClick={handleLogout}
          data-testid="logout-btn"
        >
          <LogOut className="w-5 h-5" />
          <span>خروج</span>
        </Button>
      </div>
    </aside>
  );
};

export default Sidebar;
