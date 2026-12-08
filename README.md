# Hacki AI

**Hacki AI** es un proyecto open-source de AtDev para desarrollar un modelo conversacional propio, entrenable desde cero y ejecutado localmente. Incluye Hacki CLI para npm y una aplicación web estática desplegable en Cloudflare Pages.

Hacki es una asistente virtual de IA con personalidad configurable, tono tranquilo y conversacional. Es software: no una persona ni una pareja humana.

## Estado del proyecto

- [x] Arquitectura inicial del modelo decoder-only Transformer.
- [x] Tokenizador UTF-8 byte-level.
- [x] Pipeline de entrenamiento desde corpus JSONL propio.
- [x] Runtime HTTP local enlazado exclusivamente a localhost.
- [x] Interfaz web de conversación.
- [x] Conexión opcional a ComfyUI local para generar imágenes.
- [x] CLI npm para iniciar el runtime y probar checkpoints.
- [x] Configuración de despliegue estático en Cloudflare Pages.
- [x] Evaluación de checkpoints y muestras de respuestas.
- [ ] Corpus de entrenamiento curado y con licencia compatible.
- [ ] Primer checkpoint entrenado y evaluado.
- [ ] Pruebas completas en Linux, Android y navegadores compatibles.

El modelo incluido es una arquitectura entrenable, **no un modelo preentrenado**. Hasta crear un corpus suficiente y entrenar un checkpoint, el chat local no producirá respuestas útiles.

## Arquitectura

```text
Hacki/
├── apps/web/                 # Hacki Studio: interfaz web estática
├── packages/cli/             # CLI instalable desde npm
├── src/hacki/cli.py          # CLI Python instalable desde PyPI
├── data/                     # Instrucciones para corpus JSONL
├── docs/                     # Documentación
├── src/hacki/
│   ├── model/                # Tokenizer, Transformer y entrenamiento
│   ├── runtime/              # Inferencia local HTTP
│   ├── integrations/github/  # Integración GitHub independiente
│   └── security/             # Aprobaciones de acciones
├── tests/
└── .github/workflows/        # CI y GitHub Pages
```

## Requisitos de desarrollo

- Python 3.11+
- PyTorch: `pip install -e ".[model]"`
- Para la interfaz: navegador moderno con JavaScript habilitado.
- Para imágenes: ComfyUI local, modelos instalados allí y un workflow exportado en formato API.

## Entrenamiento automatizado con GitHub Actions

El repositorio incluye un corpus inicial original en español en `data/train.jsonl` para comprobar el pipeline. Es un conjunto pequeño de arranque, no un dataset suficiente para producir un asistente competente.

El workflow `.github/workflows/train.yml` valida el JSONL y entrena el modelo en GitHub Actions cuando se actualiza `data/train.jsonl` en `main`. También puede ejecutarse manualmente desde **Actions → Hacki Training → Run workflow**, eligiendo entre 1 y 10000 pasos. El checkpoint y sus metadatos se publican como artefacto durante 30 días.

Los Pull Requests validan el corpus, pero no entrenan ni publican checkpoints. Antes de ampliar el corpus, revisa licencias, calidad, privacidad y diversidad de ejemplos.

## Preparar y entrenar el modelo

Crea `data/train.jsonl` con ejemplos propios. Cada línea es un objeto JSON con un campo `text`:

```json
{"text":"<|user|>\\nHola.\\n<|assistant|>\\n¡Hola! Soy Hacki, una asistente virtual de IA.\\n"}
```

Instala PyTorch y entrena un primer modelo experimental:

```bash
python -m pip install -e ".[model]"
python -m hacki.model.train --data data/train.jsonl --steps 1000
```

El checkpoint se guarda en `artifacts/hacki.pt`. No se incluye en Git. Los modelos pequeños entrenados con corpus modestos tienen capacidades limitadas; el número de pasos no sustituye la calidad ni el volumen de los datos.

## Ejecutar el runtime local

```bash
python -m pip install -e ".[model]"
python -m hacki.runtime.server --checkpoint artifacts/hacki.pt
```

El servidor escucha solamente en `127.0.0.1:8765`. Abre la app web publicada y configura esa dirección en Ajustes. Para desarrollo, también puedes servir `apps/web` con cualquier servidor estático local.

## Generación local de imágenes

La pestaña **Imágenes** se conecta a ComfyUI en `http://127.0.0.1:8188` por defecto. En Ajustes:
1. inicia ComfyUI con acceso CORS permitido para el origen de la app;
2. exporta un workflow con **Save (API Format)**;
3. pega el JSON del workflow;
4. indica el ID del nodo CLIP Text Encode positivo que contiene `inputs.text`.

La generación usa el modelo que tengas instalado en ComfyUI; no descarga modelos automáticamente.

## Hacki CLI para npm

El paquete está en `packages/cli` y se publica como `@atdev/hacki-cli`. Cuando esté publicado:

```bash
npm install -g @atdev/hacki-cli
hacki setup
hacki doctor
hacki serve --checkpoint ./artifacts/hacki.pt --allow-origin https://TU-PROYECTO.pages.dev
```

En otra terminal puedes ejecutar `hacki chat` o abrir Hacki Studio desde el navegador. El CLI no descarga pesos automáticamente: extrae primero `hacki.pt` desde el artefacto de GitHub Actions. Revisa [la guía del CLI](packages/cli/README.md).

El workflow `.github/workflows/npm-publish.yml` prueba y publica el paquete al crear un tag `cli-v*` o al ejecutarlo manualmente mediante npm Trusted Publishing (OIDC). Configura el publicador de GitHub Actions en los ajustes del paquete npm; no requiere guardar `NPM_TOKEN` en GitHub.

## Hacki Python para PyPI

El paquete Python se llama `hacki` y se instala desde PyPI una vez publicada la primera versión. Incluye comandos `hacki info`, `hacki doctor`, `hacki train` y `hacki serve`. PyTorch es opcional para mantener ligera la instalación base.

Instalación directa desde GitHub mientras se prepara la publicación en PyPI:

```bash
python -m pip install git+https://github.com/Reaccionador2Jeje/Hacki.git
python -m pip install "hacki[model] @ git+https://github.com/Reaccionador2Jeje/Hacki.git"
```

Después de publicar en PyPI:

```bash
python -m pip install hacki
python -m pip install "hacki[model]"
hacki info
hacki doctor
hacki train --data data/train.jsonl --steps 1000
hacki serve --checkpoint artifacts/hacki.pt
```

El workflow `.github/workflows/python-tests.yml` valida el paquete y construye wheel/sdist. `.github/workflows/pypi-publish.yml` publica mediante PyPI Trusted Publishing (OIDC) al crear un tag `python-v*`. Consulta [la guía de publicación Python](docs/PYPI_PUBLISHING.md) para configurar el publicador y el entorno `pypi` en GitHub.

## Cloudflare Pages

Conecta el repositorio `Reaccionador2Jeje/Hacki` en **Workers & Pages → Create → Pages → Connect to Git**. Usa la rama `main`, deja vacío el comando de compilación y configura `apps/web` como directorio de salida. La app es estática y no necesita un proceso de build.

La configuración también está en `wrangler.toml`; consulta [docs/CLOUDFLARE_PAGES.md](docs/CLOUDFLARE_PAGES.md) para el despliegue con Git o Wrangler.

Después del despliegue, inicia el CLI con el origen exacto de tu sitio mediante `--allow-origin`. La web y el runtime deben abrirse en el mismo dispositivo: el runtime local no se expone a Internet. GitHub Pages sigue disponible como alternativa mediante `.github/workflows/pages.yml`.

## Seguridad y privacidad

- El runtime local solo acepta conexiones loopback.
- No subas checkpoints, conversaciones privadas, contraseñas, tokens ni claves API.
- Usa datos que hayas creado o que tengan licencia explícita para entrenamiento.
- La integración GitHub tiene permisos separados; leer no concede permiso de escritura.
- La app web guarda su configuración en el almacenamiento local del navegador.

## Licencia

Consulta [LICENSE](LICENSE). Los pesos y datasets que se creen en el futuro deberán documentar sus propias fuentes y licencias.
