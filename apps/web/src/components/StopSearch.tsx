import { useEffect, useState } from 'react'
import type { BusStop } from '../api/client'
import { searchStops } from '../api/client'

interface StopSearchProps {
  selectedStop: BusStop | null
  serviceNo: string
  loading: boolean
  onSelectStop: (stop: BusStop) => void
  onServiceNoChange: (value: string) => void
  onFetch: () => void
}

export function StopSearch({
  selectedStop,
  serviceNo,
  loading,
  onSelectStop,
  onServiceNoChange,
  onFetch,
}: StopSearchProps) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<BusStop[]>([])
  const [searching, setSearching] = useState(false)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (query.trim().length < 2) {
      setResults([])
      setOpen(false)
      return
    }

    const timer = window.setTimeout(async () => {
      setSearching(true)
      try {
        const stops = await searchStops(query.trim())
        setResults(stops)
        setOpen(stops.length > 0)
      } catch {
        setResults([])
        setOpen(false)
      } finally {
        setSearching(false)
      }
    }, 300)

    return () => window.clearTimeout(timer)
  }, [query])

  function handleSelect(stop: BusStop) {
    onSelectStop(stop)
    setQuery(`${stop.stop_code} — ${stop.description}`)
    setResults([])
    setOpen(false)
  }

  return (
    <div className="search-form">
      <label className="search-field">
        Search stop
        <div className="search-input-wrap">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => results.length > 0 && setOpen(true)}
            placeholder="Orchard, 83139, Victoria St..."
            autoComplete="off"
          />
          {searching && <span className="search-status">Searching…</span>}
          {open && results.length > 0 && (
            <ul className="search-results">
              {results.map((stop) => (
                <li key={stop.stop_code}>
                  <button type="button" onClick={() => handleSelect(stop)}>
                    <span className="stop-line">
                      <span className="stop-code">{stop.stop_code}</span>
                      <span className="stop-title">{stop.description}</span>
                    </span>
                    <span className="stop-road">{stop.road_name}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </label>

      <label className="service-field">
        Service no <span className="optional">(optional)</span>
        <input
          value={serviceNo}
          onChange={(e) => onServiceNoChange(e.target.value)}
          placeholder="e.g. 15"
        />
      </label>

      {selectedStop && (
        <div className="selected-stop-card">
          <span className="selected-label">Selected stop</span>
          <p className="selected-stop-name">{selectedStop.description}</p>
          <p className="selected-stop-meta">
            <span>{selectedStop.stop_code}</span>
            <span>{selectedStop.road_name}</span>
          </p>
        </div>
      )}

      <div className="actions">
        <button type="button" onClick={onFetch} disabled={loading || !selectedStop}>
          {loading ? 'Fetching…' : 'Fetch arrivals'}
        </button>
      </div>
    </div>
  )
}
