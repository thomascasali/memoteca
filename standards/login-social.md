---
id: login-social
titolo: Login con Google e Apple
quando:
  - contains:package.json:"(passport-google|passport-apple|google-auth-library|apple-signin|@react-oauth/google)
  - contains:composer.json:"(laravel/socialite)"
  - contains:pubspec.yaml:(google_sign_in|sign_in_with_apple|firebase_auth)
---
- **Login con Google e Apple**: se l'app offre un login di terze parti, offri anche Accedi con Apple (requisito
  App Store). Il client manda l'ID token, il server lo verifica (firma, `aud`, `iss`, scadenza) e poi emette la
  propria sessione: mai fidarsi dell'email dichiarata dal client. Apple dà nome ed email solo al primo accesso,
  salvali subito. Collega gli account per identificativo del provider (`sub`), non per email. Client ID e chiavi
  nel `.env` del server, mai nel repo.
