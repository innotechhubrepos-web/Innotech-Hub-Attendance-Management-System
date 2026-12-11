import {
  Bell,
  ClipboardList,
  LayoutDashboard,
  Briefcase,
  CalendarDays,
  CheckSquare,
  History,
} from 'lucide-react'
import { DashboardShell, type NavItem } from './DashboardShell'

const memberNav: NavItem[] = [
  { label: 'Dashboard', to: '/member', icon: LayoutDashboard, end: true },
  { label: 'Sessions', to: '/member/events', icon: CalendarDays },
  { label: 'My Activities', to: '/member/activities', icon: Briefcase },
  { label: 'Activity History', to: '/member/history', icon: History },
  { label: 'My Assignments', to: '/member/assignments', icon: CheckSquare },
  { label: 'Attendance', to: '/member/attendance', icon: ClipboardList },
  { label: 'Notifications', to: '/member/notifications', icon: Bell },
]

export function MemberLayout() {
  return <DashboardShell roleLabel="Volunteer" navItems={memberNav} />
}

