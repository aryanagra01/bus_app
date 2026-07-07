import type { ArrivalResponse } from '../api/client'
import { formatLoad, formatStatus, formatTime } from '../utils/format'

interface ArrivalListProps {
  data: ArrivalResponse
}

export function ArrivalList({ data }: ArrivalListProps) {
  return (
    <section className="panel">
      <div className="meta">
        <span>Stop {data.stop_code}</span>
        <span>{formatStatus(data.status)}</span>
        <span>Fetched {new Date(data.fetched_at).toLocaleTimeString()}</span>
      </div>

      {data.services.length === 0 ? (
        <p className="empty">No services returned for this stop.</p>
      ) : (
        <ul className="services">
          {data.services.map((service) => (
            <li key={service.service_no} className="service-card">
              <h2>
                Service {service.service_no}{' '}
                <span className="operator">({service.operator})</span>
              </h2>
              {service.buses.length === 0 ? (
                <p className="empty">No upcoming buses listed.</p>
              ) : (
                <ul className="buses">
                  {service.buses.map((bus, index) => (
                    <li key={`${service.service_no}-${index}`}>
                      <strong>{bus.minutes_away ?? '?'} min</strong>
                      <span>{formatTime(bus.estimated_arrival)}</span>
                      <span>{formatLoad(bus.load)}</span>
                      {bus.wheelchair_accessible && <span>Wheelchair</span>}
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      )}

      <details className="raw">
        <summary>Raw JSON response</summary>
        <pre>{JSON.stringify(data, null, 2)}</pre>
      </details>
    </section>
  )
}
