import { spawn } from "node:child_process";
import { createInterface } from "node:readline";

export class AuthoringClient {
  constructor({ projectRoot = "/Users/karim/Project/avelune/avelune-hgss/jeu" } = {}) {
    this.sequence = 0;
    this.pending = new Map();
    this.diagnostics = "";
    this.child = spawn(process.execPath, [
      "/Users/karim/Project/avelune/avelune-studio/tools/pokemap_mcp/dist/src/index.js",
      "--authoring-package", "/Users/karim/Project/avelune/avelune-sdk/packages/map_authoring",
      "--repository-root", "/Users/karim/Project/avelune/avelune-studio",
      "--root", projectRoot,
      "--artifact-root", "/Users/karim/Project/avelune/avelune-hgss/portrait-expressions-hgss",
      "--export-root", "/Users/karim/Desktop",
      "--export-root", "/Users/karim/Library/Caches/AveluneQA/hgss-portraits-0.1.24",
      "--authoring-timeout-ms", "600000",
      "--export-timeout-ms", "600000"
    ], { stdio: ["pipe", "pipe", "pipe"] });
    this.child.stderr.on("data", data => {
      this.diagnostics = (this.diagnostics + data.toString()).slice(-6000);
    });
    createInterface({ input: this.child.stdout }).on("line", line => {
      let message;
      try { message = JSON.parse(line); } catch { return; }
      const entry = this.pending.get(message.id);
      if (!entry) return;
      clearTimeout(entry.timer);
      this.pending.delete(message.id);
      if (message.error) entry.reject(new Error(JSON.stringify(message.error)));
      else entry.resolve(message.result);
    });
    this.child.on("exit", code => {
      for (const entry of this.pending.values()) {
        clearTimeout(entry.timer);
        entry.reject(new Error("Authoring server exited " + code + ": " + this.diagnostics));
      }
      this.pending.clear();
    });
  }

  request(method, params) {
    const id = ++this.sequence;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error("Authoring request timeout: " + method));
      }, 610000);
      this.pending.set(id, { resolve, reject, timer });
      this.child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
    });
  }

  async initialize() {
    await this.request("initialize", {
      protocolVersion: "2024-11-05",
      capabilities: {},
      clientInfo: { name: "hgss-portrait-production", version: "1.0.0" }
    });
    this.child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
  }

  async call(name, args) {
    const response = await this.request("tools/call", { name, arguments: args });
    let value = response.structuredContent;
    if (!value) {
      const text = response.content?.find(item => item.type === "text")?.text;
      if (text) {
        try { value = JSON.parse(text); } catch { value = { text }; }
      }
    }
    if (response.isError || value?.ok === false) {
      throw new Error(name + ": " + JSON.stringify(value ?? response));
    }
    return value?.ok === true ? value.data : value;
  }

  close() {
    this.child.stdin.end();
    this.child.kill();
  }
}

