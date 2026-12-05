import { readFile } from "node:fs/promises";
import { createHash, randomUUID } from "node:crypto";
import { AuthoringClient } from "./authoring-client.mjs";

const root = "/Users/karim/Project/avelune/avelune-hgss/portrait-expressions-hgss/production";
const manifest = process.argv.includes("--manifest") ? process.argv[process.argv.indexOf("--manifest") + 1] : root + "/approved-dialogue-plan.json";
const steps = JSON.parse(await readFile(manifest, "utf8"));
const client = new AuthoringClient();
let opened;
let appliedCount = 0;
try {
  await client.initialize();
  opened = await client.call("pokemap_workspace", {
    operation: "open", projectRoot: "/Users/karim/Project/avelune/avelune-hgss/jeu"
  });
  for (const step of steps) {
    const current = await readFile(step.path, "utf8");
    if (current === step.source) {
      console.log(JSON.stringify({ stage: "already_applied", dialogueId: step.dialogueId }));
      continue;
    }
    const digest = createHash("sha256").update(current).digest("hex");
    if (digest !== step.beforeSha256) throw new Error("Dialogue changed in another session: " + step.dialogueId);
    const parameters = { dialogueId: step.dialogueId, source: step.source };
    const read = await client.call("pokemap_workshop", {
      operation: "read", projectHandle: opened.projectHandle, actionId: "dialogue.source_update",
      parameters, includeDocuments: false
    });
    const operationId = randomUUID();
    const planned = await client.call("pokemap_plan", {
      projectHandle: opened.projectHandle,
      request: {
        requestId: operationId, actionId: "dialogue.source_update", actionVersion: 1,
        workspaceHandle: opened.workspaceHandle, parameters,
        expectedRevision: read.snapshotRevision, idempotencyKey: operationId,
        extensions: read.planExtensions
      }
    });
    if (planned.applicable === false) throw new Error("Dialogue plan rejected: " + JSON.stringify(planned));
    const applied = await client.call("pokemap_apply", {
      operation: "apply", projectHandle: opened.projectHandle,
      planId: planned.planId, operationId
    });
    const after = await readFile(step.path, "utf8");
    if (after !== step.source) throw new Error("Dialogue source mismatch after apply: " + step.dialogueId);
    const stripped = after.replace(/^[ \t]*<<portrait [^\n]+>>\n/gm, "");
    if (stripped !== step.beforeSource.replace(/^[ \t]*<<portrait [^\n]+>>\n/gm, "")) throw new Error("Original dialogue text changed: " + step.dialogueId);
    appliedCount += 1;
    console.log(JSON.stringify({
      stage: "applied", dialogueId: step.dialogueId, lineCount: step.states.length,
      sourceTextPreserved: true, operationId, receiptId: applied.receipt?.receiptId ?? null
    }));
    await new Promise(resolve => setTimeout(resolve, 1200));
  }
  console.log(JSON.stringify({ stage: "complete", dialoguesApplied: appliedCount }));
} finally {
  if (opened?.workspaceHandle) await client.call("pokemap_workspace", { operation: "close", workspaceHandle: opened.workspaceHandle }).catch(() => {});
  client.close();
}

