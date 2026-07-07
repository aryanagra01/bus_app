import { useEffect, useState } from 'react'
import {
  addFavorite,
  fetchArrivals,
  fetchFavoriteStatus,
  fetchFavorites,
  fetchStop,
  removeFavorite,
} from './api/client'
import type { ArrivalResponse, BusStop, Favorite } from './api/client'
import { ArrivalList } from './components/ArrivalList'
import { FavoriteButton } from './components/FavoriteButton'
import { StopSearch } from './components/StopSearch'
import './App.css'

const DEFAULT_STOP = '83139'

function App() {
  const [selectedStop, setSelectedStop] = useState<BusStop | null>(null)
  const [serviceNo, setServiceNo] = useState('')
  const [data, setData] = useState<ArrivalResponse | null>(null)
  const [favorites, setFavorites] = useState<Favorite[]>([])
  const [favorited, setFavorited] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [favoriteLoading, setFavoriteLoading] = useState(false)

  useEffect(() => {
    async function loadInitialStop() {
      try {
        const stop = await fetchStop(DEFAULT_STOP)
        setSelectedStop(stop)
      } catch {
        setSelectedStop({
          stop_code: DEFAULT_STOP,
          road_name: '',
          description: `Stop ${DEFAULT_STOP}`,
          latitude: null,
          longitude: null,
        })
      }
    }

    loadInitialStop()
    refreshFavorites()
  }, [])

  useEffect(() => {
    if (!selectedStop) {
      setFavorited(false)
      return
    }

    fetchFavoriteStatus(selectedStop.stop_code)
      .then(setFavorited)
      .catch(() => setFavorited(false))
  }, [selectedStop])

  async function refreshFavorites() {
    try {
      const items = await fetchFavorites()
      setFavorites(items)
    } catch {
      setFavorites([])
    }
  }

  async function handleFetch() {
    if (!selectedStop) return

    setLoading(true)
    setError(null)

    try {
      const result = await fetchArrivals(selectedStop.stop_code, serviceNo)
      setData(result)
    } catch (err) {
      setData(null)
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  async function handleToggleFavorite() {
    if (!selectedStop) return

    setFavoriteLoading(true)
    setError(null)

    try {
      if (favorited) {
        await removeFavorite(selectedStop.stop_code)
        setFavorited(false)
      } else {
        await addFavorite(selectedStop.stop_code)
        setFavorited(true)
      }
      await refreshFavorites()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Favorite update failed')
    } finally {
      setFavoriteLoading(false)
    }
  }

  async function handleSelectFavorite(stopCode: string) {
    try {
      const stop = await fetchStop(stopCode)
      setSelectedStop(stop)
      setData(null)
    } catch {
      setError('Could not load favorite stop')
    }
  }

  return (
    <main className="page">
      <header className="header">
        <h1>Bus Arrivals</h1>
        <p>Search for a bus stop by name or code</p>
      </header>

      <section className="panel">
        <StopSearch
          selectedStop={selectedStop}
          serviceNo={serviceNo}
          loading={loading}
          onSelectStop={setSelectedStop}
          onServiceNoChange={setServiceNo}
          onFetch={handleFetch}
        />

        {selectedStop && (
          <FavoriteButton
            stopCode={selectedStop.stop_code}
            favorited={favorited}
            disabled={favoriteLoading}
            onToggle={handleToggleFavorite}
          />
        )}

        {error && <p className="message error">{error}</p>}
      </section>

      {favorites.length > 0 && (
        <section className="panel">
          <h2 className="section-title">Favorites</h2>
          <ul className="favorites-list">
            {favorites.map((favorite) => (
              <li key={favorite.stop_code}>
                <button type="button" onClick={() => handleSelectFavorite(favorite.stop_code)}>
                  <strong>{favorite.stop_code}</strong> — {favorite.description}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {data && <ArrivalList data={data} />}
    </main>
  )
}

export default App
