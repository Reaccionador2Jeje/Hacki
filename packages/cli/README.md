# @atdev/hacki-cli

CLI oficial de AtDev para iniciar y probar checkpoints experimentales de Hacki en el propio dispositivo.

## Requisitos

- Node.js 18 o superior.
- Python 3.11 o superior.
- Un checkpoint `.pt` creado por Hacki Training o por entrenamiento local.
- PyTorch se instala con `hacki setup` (la descarga puede ocupar varios GB).

## Instalar

Cuando el paquete esté publicado en npm:

```bash
npm install -g @atdev/hacki-cli
hacki setup
hacki doctor
```

## Probar un prototipo

Extrae `hacki.pt` desde el artefacto de GitHub Actions y ejecuta:

```bash
hacki serve --checkpoint ./artifacts/hacki.pt --allow-origin https://hacki.pages.dev
```

En otra terminal:

```bash
hacki chat
```

También puedes abrir la interfaz web de Hacki y conectarla a `http://127.0.0.1:8765`.

## Comandos

- `hacki setup`: instala el paquete Python del repositorio y PyTorch.
- `hacki doctor`: comprueba Node.js, Python, PyTorch y Hacki.
- `hacki serve`: inicia el runtime local. Solo permite localhost.
- `hacki chat`: conversación desde la terminal.
- `hacki models`: busca checkpoints en `artifacts/`, `models/` y `~/.hacki/models/`.

Los pesos nunca se descargan automáticamente. El servidor no se expone a Internet y los mensajes de chat se procesan en el dispositivo local.

## Desarrollo

```bash
npm test
npm pack --dry-run
```
