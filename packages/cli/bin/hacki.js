#!/usr/bin/env node
import { spawn, spawnSync } from "node:child_process";
import { createInterface } from "node:readline";
import { existsSync, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join, resolve } from "node:path";

const VERSION = "0.1.0";
const REPOSITORY = "https://github.com/Reaccionador2Jeje/Hacki.git";
const args = process.argv.slice(2);

function help() {
  console.log(`Hacki CLI v${VERSION}

Commands:
  hacki setup                         Install Hacki Python runtime + PyTorch
  hacki doctor                        Check Node, Python and runtime dependencies
  hacki serve [--checkpoint FILE]     Start the local model API
  hacki chat                          Chat with the running local runtime
  hacki models                        List local .pt checkpoints
  hacki --version                     Print version
  hacki --help                        Show this help

Examples:
  hacki setup
  hacki serve --checkpoint artifacts/hacki.pt
  hacki chat

The CLI does not download model weights automatically. Supply a checkpoint
created by Hacki Training or trained locally.`);
}

function pythonCommand() {
  return process.platform === "win32" ? "python" : "python3";
}

function run(command, commandArgs, options = {}) {
  const result = spawnSync(command, commandArgs, { stdio: "inherit", ...options });
  if (result.error) {
    console.error(`Could not start ${command}: ${result.error.message}`);
    process.exit(1);
  }
  if (result.status !== 0) process.exit(result.status ?? 1);
}

function pythonCheck() {
  const candidates = process.platform === "win32" ? ["python", "py"] : ["python3", "python"];
  for (const candidate of candidates) {
    const result = spawnSync(candidate, ["--version"], { encoding: "utf8" });
    if (result.status === 0) return candidate;
  }
  console.error("Python 3.11+ was not found. Install Python and run hacki doctor again.");
  process.exit(1);
}

function option(name, fallback) {
  const index = args.indexOf(name);
  return index >= 0 && args[index + 1] ? args[index + 1] : fallback;
}

async function chat() {
  const base = option("--url", "http://127.0.0.1:8765").replace(/\/$/, "");
  try {
    const health = await fetch(`${base}/health`);
    if (!health.ok) throw new Error(`HTTP ${health.status}`);
    const info = await health.json();
    console.log(`Hacki conectado · ${info.model ?? "modelo local"} · ${info.device ?? "CPU"}`);
  } catch (error) {
    console.error(`No se pudo conectar a ${base}: ${error.message}`);
    console.error("Inicia primero: hacki serve --checkpoint RUTA/hacki.pt");
    process.exit(1);
  }

  console.log("Escribe /exit para terminar. Tus mensajes se envían al runtime local.");
  const rl = createInterface({ input: process.stdin, output: process.stdout, prompt: "Tú > " });
  rl.prompt();
  for await (const line of rl) {
    const message = line.trim();
    if (message === "/exit" || message === "/quit") break;
    if (!message) { rl.prompt(); continue; }
    try {
      const response = await fetch(`${base}/api/chat`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ message })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? data.error ?? `HTTP ${response.status}`);
      console.log(`Hacki > ${data.reply}\n`);
    } catch (error) {
      console.error(`Error: ${error.message}`);
    }
    rl.prompt();
  }
  rl.close();
}

async function main() {
  const command = args[0];
  if (!command || command === "--help" || command === "-h") return help();
  if (command === "--version" || command === "-v") return console.log(VERSION);

  if (command === "setup") {
    const python = pythonCheck();
    console.log("Instalando Hacki y PyTorch. Puede tardar y ocupar varios GB.");
    return run(python, ["-m", "pip", "install", `hacki[model] @ git+${REPOSITORY}`]);
  }

  if (command === "doctor") {
    console.log(`Node.js: ${process.version}`);
    const python = pythonCheck();
    const version = spawnSync(python, ["--version"], { encoding: "utf8" });
    console.log(`Python: ${(version.stdout || version.stderr).trim()}`);
    const check = spawnSync(python, ["-c", "import torch, hacki; print('PyTorch:', torch.__version__); print('Hacki:', hacki.__file__)"], { encoding: "utf8" });
    if (check.status !== 0) {
      console.log("Runtime: no instalado. Ejecuta hacki setup.");
      process.exitCode = 1;
    } else {
      console.log(check.stdout.trim());
      console.log("Runtime: listo");
    }
    return;
  }

  if (command === "serve") {
    const python = pythonCheck();
    const checkpoint = resolve(option("--checkpoint", "artifacts/hacki.pt"));
    if (!existsSync(checkpoint)) {
      console.error(`No existe el checkpoint: ${checkpoint}`);
      console.error("Descarga y extrae un artefacto de Hacki Training o entrena uno localmente.");
      process.exit(1);
    }
    const host = option("--host", "127.0.0.1");
    if (!["127.0.0.1", "localhost"].includes(host)) {
      console.error("Por seguridad, Hacki CLI solo permite escuchar en localhost.");
      process.exit(1);
    }
    const port = option("--port", "8765");
    const serverArgs = ["-m", "hacki.runtime.server", "--checkpoint", checkpoint, "--host", host, "--port", port];
    const allowedOrigins = option("--allow-origin", "");
    if (allowedOrigins) serverArgs.push("--allow-origin", allowedOrigins);
    return run(python, serverArgs);
  }

  if (command === "chat") return chat();

  if (command === "models") {
    const roots = [resolve("artifacts"), resolve("models"), join(homedir(), ".hacki", "models")];
    let found = 0;
    for (const root of roots) {
      if (!existsSync(root)) continue;
      for (const name of readdirSync(root)) {
        if (name.endsWith(".pt")) {
          console.log(join(root, name));
          found++;
        }
      }
    }
    if (!found) console.log("No se encontraron checkpoints .pt en artifacts/, models/ o ~/.hacki/models/.");
    return;
  }

  console.error(`Comando desconocido: ${command}`);
  help();
  process.exitCode = 1;
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
