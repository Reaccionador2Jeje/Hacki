# Hacki

**Hacki** es una plataforma de IA local para un futuro asistente robótico: personalidad configurable, memoria controlada por el usuario, voz e integraciones externas.

## Principios

- **Local primero:** el motor conversacional debe poder ejecutarse en el propio dispositivo.
- **Privacidad:** las credenciales no se guardan en archivos del proyecto ni se imprimen en logs.
- **Permisos mínimos:** la integración GitHub comienza con el alcance `public_repo`.
- **Control humano:** leer repositorios no autoriza a modificar código. Cada escritura requiere aprobación explícita.
- **Modularidad:** núcleo, personalidad, memoria, voz e integraciones son componentes separados.

## Estado actual

Primera base funcional en Python:
- configuración desde variables de entorno;
- cliente GitHub REST API para consultar repositorios y archivos;
- inicio de sesión GitHub mediante OAuth Device Flow;
- puerta de aprobación para operaciones de escritura;
- pruebas unitarias sin credenciales ni conexión a internet.

## Requisitos

- Python 3.11 o superior.
- Una OAuth App de GitHub con **Device Flow habilitado** para iniciar sesión.

No incluyas client secrets, tokens ni contraseñas en este repositorio. Configura el identificador público de la OAuth App mediante `HACKI_GITHUB_CLIENT_ID`.

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Pruebas

```bash
python -m unittest discover -s tests -v
```

## Integración GitHub

La guía está en [docs/github-integration.md](docs/github-integration.md). La primera versión permite autenticar y consultar repositorios. Las modificaciones remotas están deliberadamente separadas y requieren aprobación explícita.

## Estructura

```text
src/hacki/
  core/          configuración y tipos comunes
  integrations/  conectores externos
  security/      aprobación y almacenamiento seguro
tests/
docs/
```

## Licencia

Consulta [LICENSE](LICENSE).
