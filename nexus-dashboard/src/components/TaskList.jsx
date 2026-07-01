import React, { useState, useEffect } from 'react'
import { useNexusSocket } from '../hooks/useNexusSocket'

export default function TaskList() {
  const { events, connectionStatus } = useNexusSocket()
  const [tasks, setTasks] = useState([])

  useEffect(() => {
    // Process task-related events to build task state
    const taskMap = {}
    
    events.forEach(event => {
      const taskId = event.data.task_id
      if (!taskId) return
      
      if (!taskMap[taskId]) {
        taskMap[taskId] = {
          id: taskId,
          description: event.data.description || '',
          workerType: event.data.worker_type || 'unknown',
          status: 'queued',
          progress: 0,
          result: '',
          updatedAt: event.timestamp
        }
      }
      
      const task = taskMap[taskId]
      
      // Update task based on event type
      if (event.type === 'task_queued') {
        task.status = 'queued'
        task.progress = 0
        task.description = event.data.description
        task.workerType = event.data.worker_type
      } else if (event.type === 'task_started') {
        task.status = event.data.status || 'started'
        task.progress = event.data.progress || 5
      } else if (event.type === 'task_progress') {
        task.status = event.data.status || task.status
        task.progress = event.data.progress || task.progress
      } else if (event.type === 'task_completed') {
        task.status = 'completed'
        task.progress = event.data.progress || 100
        task.result = event.data.result || ''
      } else if (event.type === 'task_failed') {
        task.status = 'failed'
        task.progress = event.data.progress || 0
        task.result = event.data.error || 'Unknown error'
      }
      
      task.updatedAt = event.timestamp
    })
    
    // Convert to array and sort by most recently updated
    const taskArray = Object.values(taskMap)
      .sort((a, b) => b.updatedAt - a.updatedAt)
    
    setTasks(taskArray)
  }, [events])

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return '#28a745'
      case 'failed': return '#dc3545'
      case 'running':
      case 'started':
      case 'planning':
      case 'generating':
      case 'validating':
      case 'writing': return '#ffc107'
      case 'queued': return '#17a2b8'
      default: return '#6c757d'
    }
  }

  return (
    <div className="task-list">
      <h2>Task List</h2>
      <div className="connection-status">
        Status: <span className={connectionStatus}>{connectionStatus}</span>
      </div>
      {tasks.length === 0 ? (
        <p className="empty-state">No tasks yet. Send a message to create tasks.</p>
      ) : (
        <ul className="tasks-list">
          {tasks.map(task => (
            <li key={task.id} className="task-item">
              <div className="task-header">
                <span className="task-id">#{task.id.substring(0, 8)}</span>
                <span className="task-worker">[{task.workerType}]</span>
              </div>
              <div className="task-description">
                {task.description}
              </div>
              <div className="task-progress">
                <div className="progress-bar">
                  <div 
                    className="progress-fill" 
                    style={{ width: `${task.progress}%`, backgroundColor: getStatusColor(task.status) }}
                  ></div>
                </div>
                <span className="progress-text">
                  {task.progress}% - {task.status.charAt(0).toUpperCase() + task.status.slice(1)}
                </span>
              </div>
              {task.result && (
                <div className="task-result">
                  <strong>Result:</strong> {task.result.substring(0, 100)}{task.result.length > 100 ? '...' : ''}
                </div>
              )}
              <div className="task-timestamp">
                {new Date(task.updatedAt).toLocaleString()}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}