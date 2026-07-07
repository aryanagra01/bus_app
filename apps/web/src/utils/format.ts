const LOAD_LABELS: Record<string, string> = {
  SEA: 'Seats available',
  SDA: 'Standing available',
  LSD: 'Limited standing',
}

export function formatLoad(load: string | null): string {
  if (!load) return 'Unknown load'
  return LOAD_LABELS[load] ?? load
}

export function formatTime(iso: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatStatus(status: string): string {
  switch (status) {
    case 'in_service':
      return 'Buses in service'
    case 'no_buses':
      return 'No buses running / no data from LTA'
    case 'lta_unavailable':
      return 'LTA unavailable'
    default:
      return status
  }
}
