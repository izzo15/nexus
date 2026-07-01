import { useState, useEffect, useCallback, useRef } from 'react'

export const useNexusSocket = () => {
  const [events, setEvents] = useState([])
  const [connectionStatus, setConnectionStatus] = useState('disconnected')
  const wsRef = useRef(null)

  useEffect(() => {
    let isMounted = true
    
    const connect = () => {
      if (wsRef.current?.readyState === WebSocket.OPEN) return
      
      const ws = new WebSocket('ws://127.0.0.1:8000/v1/ws/stream')
      wsRef.current = ws
      
      ws.onopen = () => {
        if (isMounted) setConnectionStatus('connected')
      }

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        if (isMounted) {
          setEvents(prev => [...prev.slice(-99), data])
        }
      }

      ws.onclose = () => {
        if (isMounted) setConnectionStatus('disconnected')
        wsRef.current = null
      }

      ws.onerror = () => {
        if (isMounted) setConnectionStatus('error')
      }
    }

    connect()

    return () => {
      isMounted = false
    }
  }, [])

  const sendMessage = useCallback((message) => {
    const ws = wsRef.current
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: 'chat',
        message: message,
        user_id: 'dashboard_user'
      }))
    }
  }, [])

  return { events, connectionStatus, sendMessage }
}
