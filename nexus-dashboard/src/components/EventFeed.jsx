import React, { useState, useEffect } from 'react'
import { useNexusSocket } from '../hooks/useNexusSocket'

export default function EventFeed() {
  const { events, connectionStatus } = useNexusSocket()
  const [filteredEvents, setFilteredEvents] = useState([])

  useEffect(() => {
    // Show all events, most recent first
    const sortedEvents = [...events].sort((a, b) => b.timestamp - a.timestamp)
    setFilteredEvents(sortedEvents.slice(0, 50)) // Show last 50 events
  }, [events])

  const getEventTypeColor = (type) => {
    const colors = {
      'request_received': '#17a2b8',
      'route_matched': '#6f42c1',
      'fallback_to_llm': '#fd7e14',
      'task_queued': '#20c997',
      'task_started': '#ffc107',
      'task_progress': '#fd7e14',
      'task_completed': '#28a745',
      'task_failed': '#dc3545'
    }
    return colors[type] || '#6c757d'
  }

  return (
    <div className="event-feed">
      <h2>Event Feed</h2>
      <div className="connection-status">
        Status: <span className={connectionStatus}>{connectionStatus}</span>
      </div>
      <div className="event-filters">
        <button 
          className="filter-btn active"
          onClick={() => setFilteredEvents([...events].sort((a, b) => b.timestamp - a.timestamp).slice(0, 50))}
        >
          All Events
        </button>
        <button 
          className="filter-btn"
          onClick={() => {
            const taskEvents = events.filter(e => 
              e.type.startsWith('task_') || 
              e.type === 'request_received' || 
              e.type === 'route_matched' ||
              e.type === 'fallback_to_llm'
            )
            setFilteredEvents([...taskEvents].sort((a, b) => b.timestamp - a.timestamp).slice(0, 50))
          }}
        >
          Task Events
        </button>
        <button 
          className="filter-btn"
          onClick={() => {
            const filtered = events.filter(e => 
              e.type === 'request_received' || 
              e.type === 'route_matched' ||
              e.type === 'fallback_to_llm'
            )
            setFilteredEvents([...filtered].sort((a, b) => b.timestamp - a.timestamp).slice(0, 50))
          }}
        >
          Router Events
        </button>
      </div>
      <div className="events-list">
        {filteredEvents.length === 0 ? (
          <p className="empty-state">No events yet. Send a message to generate events.</p>
        ) : (
          <ul className="events-ul">
            {filteredEvents.map(event => (
              <li key={event.id} className="event-item">
                <div className="event-header">
                  <span className="event-type" style={{ backgroundColor: getEventTypeColor(event.type) }}>
                    {event.type}
                  </span>
                  <span className="event-time">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </span>
                </div>
                <div className="event-data">
                  <pre>{JSON.stringify(event.data, null, 2)}</pre>
                </div>
                {event.trace_id && (
                  <div className="event-trace">
                    Trace ID: {event.trace_id.substring(0, 8)}...
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}