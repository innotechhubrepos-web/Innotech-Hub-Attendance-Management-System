import { Outlet } from 'react-router-dom'
import { Logo } from '@/components/common/Logo'
import { BackendStatusPanel } from '@/components/common/BackendStatusPanel'

/**
 * Layout for public/authentication screens: a centered card on a soft
 * gradient. Redirect-if-already-authenticated logic lives in the pages.
 *
 * The backend diagnostic is mounted here because sign-in is where a
 * misconfigured API origin or a missing CORS header first bites — and where
 * the failure is otherwise indistinguishable from "wrong password". It renders
 * only in development (the guard is inside the component).
 */
export function AuthLayout() {
  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-background px-4 py-10">
      {/* Decorative background */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(60rem_60rem_at_50%_-10%,hsl(var(--primary)/0.10),transparent)]"
      />

      <div className="mb-8">
        <Logo />
      </div>

      <div className="w-full max-w-md">
        <Outlet />
        <BackendStatusPanel className="mt-6" />
      </div>

      <p className="mt-8 text-center text-xs text-muted-foreground">
        InnoTech-Hub Attendance &amp; Activity Tracking
      </p>
    </div>
  )
}
