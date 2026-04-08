/**
 * Keycloak instance — initialized once and reused everywhere.
 * Configured for the local `finrag` realm with PKCE.
 */
import Keycloak from 'keycloak-js'

const keycloak = new Keycloak({
  url: 'http://localhost:8080',
  realm: 'finrag',
  clientId: 'finrag-app',
})

export default keycloak
