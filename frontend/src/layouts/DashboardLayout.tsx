import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, Users, UserSquare, Phone, Megaphone, Briefcase,
  CheckSquare, MessageSquare, AlertTriangle, BarChart3, Bell, LogOut,
  Menu, Sun, Moon, Calendar, Trophy, Target, Settings, Shield, FileText,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { useAuth } from '@/hooks/useAuth';
import { useNotifications } from '@/hooks/useNotifications';
import { toggleTheme } from '@/store/themeSlice';
import { KeyboardShortcuts } from '@/components/shared/KeyboardShortcuts';
import { QuickAddFAB } from '@/components/shared/QuickAddFAB';
import { ChatbotWidget } from '@/components/shared/ChatbotWidget';
import type { RootState } from '@/store';
import toast from 'react-hot-toast';

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  minLevel?: number;
  roles?: string[];
  group?: string;
}

const NAV_ITEMS: NavItem[] = [
  // Overview
  { to: '/dashboard', label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" />, group: 'main' },
  // Sales
  { to: '/leads', label: 'Leads', icon: <UserSquare className="w-4 h-4" />, group: 'sales' },
  { to: '/call-logs', label: 'Call Logs', icon: <Phone className="w-4 h-4" />, roles: ['Telecaller', 'Admin', 'Founder'], group: 'sales' },
  { to: '/campaigns', label: 'Campaigns', icon: <Megaphone className="w-4 h-4" />, roles: ['Marketing', 'Admin', 'Founder'], group: 'sales' },
  { to: '/deals', label: 'Deals', icon: <Briefcase className="w-4 h-4" />, roles: ['Accounts', 'Admin', 'Founder'], group: 'sales' },
  { to: '/quotations', label: 'Quotations', icon: <FileText className="w-4 h-4" />, minLevel: 2, group: 'sales' },
  { to: '/proposals', label: 'Proposals', icon: <FileText className="w-4 h-4" />, minLevel: 2, group: 'sales' },
  { to: '/recurring-deals', label: 'Recurring', icon: <Trophy className="w-4 h-4" />, minLevel: 2, group: 'sales' },
  { to: '/payment-logs', label: 'Payments', icon: <Briefcase className="w-4 h-4" />, minLevel: 2, group: 'sales' },
  // Productivity
  { to: '/tasks', label: 'Tasks', icon: <CheckSquare className="w-4 h-4" />, group: 'work' },
  { to: '/calendar', label: 'Calendar', icon: <Calendar className="w-4 h-4" />, group: 'work' },
  { to: '/goals', label: 'Goals', icon: <Target className="w-4 h-4" />, group: 'work' },
  { to: '/leaderboard', label: 'Leaderboard', icon: <Trophy className="w-4 h-4" />, group: 'work' },
  { to: '/video-calls', label: 'Video Calls', icon: <Phone className="w-4 h-4" />, group: 'work' },
  { to: '/analytics', label: 'Analytics', icon: <BarChart3 className="w-4 h-4" />, minLevel: 2, group: 'work' },
  // Communication
  { to: '/messages', label: 'Messages', icon: <MessageSquare className="w-4 h-4" />, group: 'comms' },
  { to: '/announcements', label: 'Announcements', icon: <Bell className="w-4 h-4" />, group: 'comms' },
  { to: '/whatsapp', label: 'WhatsApp', icon: <MessageSquare className="w-4 h-4" />, group: 'comms' },
  { to: '/sms', label: 'SMS', icon: <Phone className="w-4 h-4" />, group: 'comms' },
  { to: '/escalations', label: 'Escalations', icon: <AlertTriangle className="w-4 h-4" />, minLevel: 2, group: 'comms' },
  // HR
  { to: '/leaves', label: 'Leaves', icon: <Calendar className="w-4 h-4" />, group: 'hr' },
  { to: '/attendance', label: 'Attendance', icon: <CheckSquare className="w-4 h-4" />, group: 'hr' },
  { to: '/performance', label: 'Reviews', icon: <Trophy className="w-4 h-4" />, minLevel: 2, group: 'hr' },
  { to: '/team-availability', label: 'Team Status', icon: <Users className="w-4 h-4" />, minLevel: 2, group: 'hr' },
  // Admin
  { to: '/email-templates', label: 'Email Templates', icon: <MessageSquare className="w-4 h-4" />, minLevel: 2, group: 'admin' },
  { to: '/workflows', label: 'Workflows', icon: <Settings className="w-4 h-4" />, minLevel: 2, group: 'admin' },
  { to: '/reports', label: 'Reports', icon: <BarChart3 className="w-4 h-4" />, minLevel: 2, group: 'admin' },
  { to: '/comparison', label: 'Comparison', icon: <BarChart3 className="w-4 h-4" />, minLevel: 2, group: 'admin' },
  { to: '/dashboard-builder', label: 'My Dashboard', icon: <LayoutDashboard className="w-4 h-4" />, group: 'admin' },
  { to: '/users', label: 'Users', icon: <Users className="w-4 h-4" />, minLevel: 3, group: 'admin' },
  { to: '/deal-approvals', label: 'Deal Approvals', icon: <CheckSquare className="w-4 h-4" />, minLevel: 2, group: 'admin' },
  { to: '/audit', label: 'Audit Log', icon: <Shield className="w-4 h-4" />, minLevel: 3, group: 'admin' },
  { to: '/webhooks', label: 'Webhooks', icon: <Settings className="w-4 h-4" />, minLevel: 3, group: 'admin' },
  { to: '/settings', label: 'Settings', icon: <Settings className="w-4 h-4" />, minLevel: 3, group: 'admin' },
  // Tools
  { to: '/products', label: 'Product Catalog', icon: <Briefcase className="w-4 h-4" />, group: 'tools' },
  { to: '/booking', label: 'Booking Page', icon: <Calendar className="w-4 h-4" />, group: 'tools' },
  { to: '/qr', label: 'QR Generator', icon: <Shield className="w-4 h-4" />, group: 'tools' },
  { to: '/email-tracking', label: 'Email Tracking', icon: <MessageSquare className="w-4 h-4" />, group: 'tools' },
  { to: '/2fa', label: '2FA Security', icon: <Shield className="w-4 h-4" />, group: 'tools' },
  { to: '/notification-settings', label: 'Alert Settings', icon: <Bell className="w-4 h-4" />, group: 'tools' },
];

const GROUP_LABELS: Record<string, string> = {
  main: 'Overview', sales: 'Sales', work: 'Productivity',
  comms: 'Communication', hr: 'HR & People', admin: 'Administration', tools: 'Tools',
};

export default function DashboardLayout() {
  const { user, logoutUser } = useAuth();
  const { unreadCount } = useNotifications();
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const theme = useSelector((s: RootState) => s.theme.mode);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  function handleLogout() {
    logoutUser();
    toast.success('Logged out');
    navigate('/login');
  }

  function isVisible(item: NavItem): boolean {
    if (!user) return false;
    if (item.minLevel && user.hierarchy_level < item.minLevel) return false;
    if (item.roles && !item.roles.includes(user.role?.name ?? '')) return false;
    return true;
  }

  const visibleItems = NAV_ITEMS.filter(isVisible);
  const groups = [...new Set(visibleItems.map((i) => i.group ?? 'main'))];

  return (
    <div className="flex h-screen overflow-hidden" style={{ backgroundColor: 'var(--bg-secondary)' }}>
      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/50 z-20 lg:hidden" onClick={() => setSidebarOpen(false)} />
      )}

      {/* Sidebar */}
      <aside className={`fixed lg:static inset-y-0 left-0 z-30 w-60 border-r flex flex-col transform transition-transform duration-200 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}
        style={{ backgroundColor: 'var(--bg-sidebar)', borderColor: 'var(--border-color)' }}>
        <div className="flex items-center gap-2 px-5 py-4 border-b" style={{ borderColor: 'var(--border-color)' }}>
          <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center text-white font-bold text-sm flex-shrink-0">TC</div>
          <span className="font-semibold text-sm" style={{ color: 'var(--text-primary)' }}>Tharamac CRM</span>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2">
          {groups.map((group) => {
            const items = visibleItems.filter((i) => (i.group ?? 'main') === group);
            return (
              <div key={group} className="mb-3">
                <p className="px-3 mb-1 text-[10px] font-semibold uppercase tracking-widest" style={{ color: 'var(--text-secondary)' }}>
                  {GROUP_LABELS[group] ?? group}
                </p>
                {items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                        isActive ? 'bg-primary-50 text-primary-700' : 'hover:bg-gray-100'
                      }`
                    }
                    style={({ isActive }) => isActive ? {} : { color: 'var(--text-secondary)' }}
                    onClick={() => setSidebarOpen(false)}
                  >
                    {item.icon}
                    {item.label}
                  </NavLink>
                ))}
              </div>
            );
          })}
        </nav>

        <div className="border-t px-3 py-3" style={{ borderColor: 'var(--border-color)' }}>
          <NavLink to="/profile" className="flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-gray-100 transition-colors" onClick={() => setSidebarOpen(false)}>
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt="" className="w-8 h-8 rounded-full object-cover" />
            ) : (
              <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-xs">
                {user?.full_name?.charAt(0) ?? 'U'}
              </div>
            )}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>{user?.full_name}</p>
              <p className="text-xs truncate" style={{ color: 'var(--text-secondary)' }}>{user?.role?.name}</p>
            </div>
          </NavLink>
          <button onClick={handleLogout} className="w-full flex items-center gap-3 px-3 py-2 mt-1 rounded-lg text-sm transition-colors hover:bg-gray-100" style={{ color: 'var(--text-secondary)' }}>
            <LogOut className="w-4 h-4" /> Sign out
          </button>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="border-b px-4 py-3 flex items-center justify-between flex-shrink-0" style={{ backgroundColor: 'var(--bg-primary)', borderColor: 'var(--border-color)' }}>
          <button className="lg:hidden" style={{ color: 'var(--text-secondary)' }} onClick={() => setSidebarOpen(true)}>
            <Menu className="w-5 h-5" />
          </button>
          <div className="flex-1" />
          <div className="flex items-center gap-2">
            <button onClick={() => dispatch(toggleTheme())} className="p-2 rounded-lg transition-colors hover:bg-gray-100" style={{ color: 'var(--text-secondary)' }} title="Toggle dark mode">
              {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>
            <NavLink to="/notifications" className="relative p-2 rounded-lg transition-colors hover:bg-gray-100" style={{ color: 'var(--text-secondary)' }}>
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-4 h-4 bg-red-500 rounded-full text-white text-[10px] flex items-center justify-center font-bold">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </NavLink>
            <NavLink to="/profile" className="flex items-center gap-2 text-sm font-medium px-2 py-1 rounded-lg hover:bg-gray-100 transition-colors" style={{ color: 'var(--text-primary)' }}>
              {user?.avatar_url ? (
                <img src={user.avatar_url} alt="" className="w-7 h-7 rounded-full object-cover" />
              ) : (
                <div className="w-7 h-7 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-xs">
                  {user?.full_name?.charAt(0) ?? 'U'}
                </div>
              )}
              <span className="hidden sm:block">{user?.full_name}</span>
            </NavLink>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
      <KeyboardShortcuts />
      <ChatbotWidget />
      <QuickAddFAB />
    </div>
  );
}
