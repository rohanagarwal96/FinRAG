import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import LandingPage from './components/LandingPage.jsx'
import './index.css'
import keycloak from './auth/keycloak.js'

keycloak
  .init({
    onLoad: 'check-sso',
    pkceMethod: 'S256',
    checkLoginIframe: false,
    silentCheckSsoRedirectUri: window.location.origin + '/silent-check-sso.html',
  })
  .then((authenticated) => {
    createRoot(document.getElementById('root')).render(
      <React.StrictMode>
        {authenticated ? <App /> : <LandingPage />}
      </React.StrictMode>
    )
  })
  .catch(() => {
    // Keycloak unreachable — still show landing page so users aren't stuck
    createRoot(document.getElementById('root')).render(
      <React.StrictMode>
        <LandingPage keycloakDown />
      </React.StrictMode>
    )
  })
