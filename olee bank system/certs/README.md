# Stage 9A local HTTPS certificate

The files in this directory are a **self-signed development certificate** for the Olee SecureBank university prototype.

They are **not** issued by a public certificate authority. Browsers will warn that the connection is not trusted until you accept the local certificate for `https://127.0.0.1:5000/` or `https://localhost:5000/`. That warning is expected for this coursework demo.

Do not use this certificate in production. Do not commit `*.pem`, `*.key`, or `*.crt` files. The TLS private key is stored only on disk, never in the database or in Flask templates.

Generate the local pair once, after configuring `.env`:

```powershell
flask --app app generate-tls-cert
```
