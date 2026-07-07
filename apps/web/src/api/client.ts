export type ArrivalStatus = 'in_service' | 'no_buses' | 'lta_unavailable'

export interface BusArrival {
  estimated_arrival: string | null
  minutes_away: number | null
  load: string | null
  wheelchair_accessible: boolean
  type: string | null
  monitored: boolean
}

export interface ServiceArrival {
  service_no: string
  operator: string
  buses: BusArrival[]
}

export interface ArrivalResponse {
  stop_code: string
  fetched_at: string
  cache_hit: boolean
  status: ArrivalStatus
  services: ServiceArrival[]
}

export interface BusStop {
  stop_code: string
  road_name: string
  description: string
  latitude: number | null
  longitude: number | null
}

export interface Favorite {
  stop_code: string
  description: string
  road_name: string
  created_at: string
}

export async function fetchArrivals(
  stopCode: string,
  service?: string,
): Promise<ArrivalResponse> {
  const params = new URLSearchParams()
  if (service?.trim()) {
    params.set('service', service.trim())
  }

  const query = params.toString()
  const url = `/api/arrivals/${stopCode}${query ? `?${query}` : ''}`
  const response = await fetch(url)

  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail =
      typeof body.detail === 'string'
        ? body.detail
        : `Request failed (${response.status})`
    throw new Error(detail)
  }

  return response.json()
}

export async function fetchHealth(): Promise<{ status: string }> {
  const response = await fetch('/health')
  if (!response.ok) {
    throw new Error('Backend health check failed')
  }
  return response.json()
}

export async function searchStops(query: string): Promise<BusStop[]> {
  const params = new URLSearchParams({ q: query })
  const response = await fetch(`/api/stops/search?${params}`)
  if (!response.ok) {
    throw new Error('Stop search failed')
  }
  return response.json()
}

export async function fetchStop(stopCode: string): Promise<BusStop> {
  const response = await fetch(`/api/stops/${stopCode}`)
  if (!response.ok) {
    throw new Error('Stop not found')
  }
  return response.json()
}

export async function fetchFavorites(): Promise<Favorite[]> {
  const response = await fetch('/api/favorites')
  if (!response.ok) {
    throw new Error('Failed to load favorites')
  }
  return response.json()
}

export async function fetchFavoriteStatus(stopCode: string): Promise<boolean> {
  const response = await fetch(`/api/favorites/${stopCode}/status`)
  if (!response.ok) {
    return false
  }
  const body = await response.json()
  return body.favorited === true
}

export async function addFavorite(stopCode: string): Promise<void> {
  const response = await fetch('/api/favorites', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ stop_code: stopCode }),
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail ?? 'Failed to save favorite')
  }
}

export async function removeFavorite(stopCode: string): Promise<void> {
  const response = await fetch(`/api/favorites/${stopCode}`, { method: 'DELETE' })
  if (!response.ok) {
    throw new Error('Failed to remove favorite')
  }
}
