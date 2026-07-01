import React, { useState, useRef, useEffect } from 'react'

const API = 'http://localhost:8000/v1/chat'

export default function ChatWindow() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      reasoning: null,
      content: "Hello! I'm Nexus. Enable Deep Thinking to see my reasoning, or flip the Web Search toggle to research the internet.\n\nTry asking: 'Explain quantum computing in simple terms' with Deep Think enabled.",
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [useWeb, setUseWeb] = useState(false)
  const [deepThinking, setDeepThinking] = useState(true)
  const chatEndRef = useRef(null)

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    const text = input.trim()
    if (!text || sending) return

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: text }])
    setInput('')
    setSending(true)

    // Create a placeholder assistant message that will be updated
    const assistantIdx = messages.length + 1
    setMessages(prev => [...prev, { role: 'assistant', reasoning: '', content: '', streaming: true }])

    try {
      const res = await fetch(`${API}/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, use_web: useWeb, deep_thinking: deepThinking }),
      })

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let reasoning = ''
      let answer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const jsonStr = line.slice(6)
          try {
            const event = JSON.parse(jsonStr)

            if (event.type === 'reasoning_final') {
              reasoning = event.content
              setMessages(prev => {
                const updated = [...prev]
                updated[assistantIdx] = {
                  ...updated[assistantIdx],
                  reasoning,
                  streaming: true,
                }
                return updated
              })
            } else if (event.type === 'answer') {
              answer += event.content
              setMessages(prev => {
                const updated = [...prev]
                updated[assistantIdx] = {
                  ...updated[assistantIdx],
                  reasoning,
                  content: answer,
                  streaming: true,
                }
                return updated
              })
            } else if (event.type === 'done' || event.type === 'answer_final') {
              setMessages(prev => {
                const updated = [...prev]
                updated[assistantIdx] = {
                  role: 'assistant',
                  reasoning,
                  content: answer || reasoning,
                  streaming: false,
                }
                return updated
              })
            } else if (event.type === 'error') {
              setMessages(prev => {
                const updated = [...prev]
                updated[assistantIdx] = {
                  role: 'assistant',
                  content: `Error: ${event.content}`,
                  streaming: false,
                }
                return updated
              })
            }
          } catch (e) {
            // Ignore malformed JSON
          }
        }
      }
    } catch (err) {
      setMessages(prev => {
        const updated = [...prev]
        updated[assistantIdx] = {
          role: 'assistant',
          content: 'Connection error. Is the server running?',
          streaming: false,
        }
        return updated
      })
    } finally {
      setSending(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="chat-window">
      <div className="chat-header">
        <h3>Chat with Nexus</h3>
        <div className="chat-controls">
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={deepThinking}
              onChange={(e) => setDeepThinking(e.target.checked)}
            />
            <span>🧠 Deep Think</span>
          </label>
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={useWeb}
              onChange={(e) => setUseWeb(e.target.checked)}
            />
            <span>🌐 Web</span>
          </label>
          <span className="chat-status">Online</span>
        </div>
      </div>

      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            {msg.reasoning && (
              <details className="reasoning-box">
                <summary>🧠 Reasoning</summary>
                <p>{msg.reasoning}</p>
              </details>
            )}
            <div className="chat-bubble">
              {msg.content}
              {msg.streaming && !msg.content && (
                <span className="typing">
                  <span className="dot" /><span className="dot" /><span className="dot" />
                </span>
              )}
            </div>
          </div>
        ))}
        <div ref={chatEndRef} />
      </div>

      <div className="chat-input-area">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask Nexus something..."
          disabled={sending}
        />
        <button onClick={handleSend} disabled={sending || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  )
}