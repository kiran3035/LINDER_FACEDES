'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: '▦' },
  { name: 'Matched Bids', href: '/matches', icon: '★' },
  { name: 'All Opportunities', href: '/opportunities', icon: '◉' },
  { name: 'Sources', href: '/sources', icon: '⊕' },
  { name: 'Settings', href: '/settings', icon: '⚙' },
];

interface SidebarProps {
  userEmail?: string;
  userRole?: string;
}

export default function Sidebar({ userEmail, userRole }: SidebarProps) {
  const pathname = usePathname();

  return (
    <aside className="w-64 min-h-screen bg-gray-900 flex flex-col">
      {/* Brand */}
      <div className="px-6 py-5 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-brand-500 rounded-lg flex items-center justify-center text-white font-bold text-sm">
            LF
          </div>
          <div>
            <p className="text-white font-semibold text-sm leading-tight">Bid Intelligence</p>
            <p className="text-gray-500 text-xs">Lindner Facades</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navigation.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(item.href + '/');
          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-brand-600 text-white'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800'
              )}
            >
              <span className="text-base">{item.icon}</span>
              {item.name}
            </Link>
          );
        })}
      </nav>

      {/* User info */}
      <div className="px-4 py-4 border-t border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-gray-700 rounded-full flex items-center justify-center text-gray-300 text-sm font-medium uppercase">
            {userEmail?.[0] || 'U'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm text-white truncate">{userEmail || 'User'}</p>
            <p className="text-xs text-gray-500 capitalize">{userRole || 'analyst'}</p>
          </div>
        </div>
        <button
          onClick={() => {
            localStorage.removeItem('access_token');
            window.location.href = '/login';
          }}
          className="mt-3 w-full text-xs text-gray-500 hover:text-gray-300 text-left"
        >
          Sign out →
        </button>
      </div>
    </aside>
  );
}
