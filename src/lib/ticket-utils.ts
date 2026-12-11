const LABELS: Record<string, string> = {
  PENDING: 'Pending',
  OPEN: 'Pending',
  APPROVED: 'Approved',
  REJECTED: 'Rejected',
  CANCELLED: 'Cancelled',
  USED: 'Used',
  RESOLVED: 'Resolved',
}

const COLORS: Record<string, string> = {
  PENDING: 'bg-amber-100 text-amber-800',
  OPEN: 'bg-amber-100 text-amber-800',
  APPROVED: 'bg-green-100 text-green-800',
  REJECTED: 'bg-red-100 text-red-800',
  CANCELLED: 'bg-slate-100 text-slate-700',
  USED: 'bg-blue-100 text-blue-800',
  RESOLVED: 'bg-blue-100 text-blue-800',
}

export function getTicketStatusLabel(status: string): string {
  return LABELS[status] ?? status
}

export function getTicketStatusColor(status: string): string {
  return COLORS[status] ?? 'bg-slate-100 text-slate-700'
}

/** PENDING/OPEN tickets are the ones an admin can act on. */
export function isTicketPending(status: string): boolean {
  return status === 'PENDING' || status === 'OPEN'
}

export function formatTicketTime(iso: string): string {
  return new Date(iso).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
