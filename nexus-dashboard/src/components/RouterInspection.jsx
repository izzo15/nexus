import React, { useState } from 'react'

export default function RouterInspection() {
  const [input, setInput] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleInspect = async () => {
    if (!input.trim()) return
    
    setLoading(true)
    setResult(null)
    
    try {
      const response = await fetch('http://localhost:8000/v1/inspect', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ message: input })
      })
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      
      const data = await response.json()
      setResult(data)
    } catch (error) {
      setResult({ error: error.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="router-inspection">
      <h2>Router Inspection</h2>
      <p>Test what the router would do with a given input without executing it.</p>
      <div className="inspection-form">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Enter a message to inspect..."
          onKeyDown={(e) => e.key === 'Enter' && handleInspect(e)}
        />
        <button onClick={handleInspect} disabled={loading}>
          {loading ? 'Inspecting...' : 'Inspect'}
        </button>
      </div>
      
      {result && (
        <div className="inspection-result">
          <h3>Inspection Result:</h3>
          {result.error ? (
            <div className="error">
              <strong>Error:</strong> {result.error}
            </div>
          ) : (
            <>
              <div className="result-item">
                <strong>Intent:</strong> 
                <span className="intent-value">
                  {result.intent || 'None (fallback to LLM)'}
                </span>
              </div>
              <div className="result-item">
                <strong>Confidence:</strong> 
                <span className="confidence-value">
                  {(result.confidence * 100).toFixed(1)}%
                </span>
              </div>
              <div className="result-item">
                <strong>Fallback to LLM:</strong> 
                <span className="fallback-value">
                  {result.fallback_to_llm ? 'Yes' : 'No'}
                </span>
              </div>
              {result.all_intents && result.all_intents.length > 0 && (
                <div className="result-item">
                  <strong>All Intents:</strong>
                  <ul className="intents-list">
                    {result.all_intents.map((intent, index) => (
                      <li key={index}>
                        {intent.intent}: {(intent.confidence * 100).toFixed(1)}%
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  )
}