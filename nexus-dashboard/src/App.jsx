import React, { useState, useEffect } from 'react'
import ConsumerDashboard from './pages/NexusOverview'
import ChatWindow from './components/ChatWindow'
import './App.css'

function App() {
  return (
    <div className="App">
      <ConsumerDashboard />
      <ChatWindow />
    </div>
  )
}

export default App