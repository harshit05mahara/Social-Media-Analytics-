import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx' // This line requires App.tsx to have a 'default export'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
