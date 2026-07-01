import React, { useState, useEffect } from 'react'
import { useNexusSocket } from '../hooks/useNexusSocket'

export default function ChatPanel() {
  const { events, sendMessage, connectionStatus } = useNexusSocket()
  const [input, setInput] = useState('')
  const [messages, setMessages] = useState([])

  useEffect(() => {
    // Extract chat responses from events
    const chatMessages = events
      .filter(e => e.type === 'response')
      .map(e => ({
        id: e.id,
        text: e.data.response,
        timestamp: e.timestamp,
        isUser: false
      }))
    
    // We'll manage user messages separately in state
    // This effect just ensures we have the latest bot responses
    setMessages(prev => {
      // Keep existing user messages and update bot messages
      const userMessages = prev.filter(m => m.isUser)
      return [...userMessages, ...chatMessages]
    })
  }, [events])

  const handleSubmit = (e) => {
    e.preventDefault()
    if (input.trim()) {
      setMessages(prev => [...prev, {
        id: Date.now(),
        text: input,
        timestamp: Date.now(),
        isUser: true
      }])
      sendMessage(input)
      setInput('')
    }
  }

  return (
    <div className="chat-panel">
      <h2>Chat Panel</h2>
      <div className="connection-status">
        Status: <span className={connectionStatus}>{connectionStatus}</span>
      </div>
      <div className="chat-messages">
        {messages.map(msg => (
          <div key={msg.id} className={`message ${msg.isUser ? 'user' : 'bot'}`}>
            <div className="message-content">
              {msg.text}
            </div>
            <div className="message-meta">
              {msg.isUser ? 'You' : 'Nexus'} 
              <span className="timestamp">
                {new Date(msg.timestamp).toLocaleTimeString()}
              </span>
            </div>
          </div>
        ))}
      </div>
      <form onSubmit={handleSubmit} className="chat-form">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message to Nexus..."
          onKeyDown={(e) => e.key === 'Enter' && handleSubmit(e)}
        />
        <button type="submit">Send</button>
      </form>
    </div>
  )
}