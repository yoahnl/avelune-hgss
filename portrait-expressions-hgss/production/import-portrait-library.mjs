import { readFile } from "node:fs/promises";
import { createHash, randomUUID } from "node:crypto";
import { AuthoringClient } from "./authoring-client.mjs";

const root = "/Users/karim/Project/avelune/avelune-hgss/portrait-expressions-hgss/production";
const game = "/Users/karim/Project/avelune/avelune-hgss/jeu";
const selected = JSON.parse(await readFile(root + "/selected-portraits.json", "utf8"));
const ledger = JSON.parse(await readFile(root + "/production-ledger.json", "utf8"));
const bound = new Set(ledger.bindings.map(row => row.designId));
const records = JSON.parse(await readFile(game + "/assets/.pokemap-assets.json", "utf8")).records;
const hashes = new Set();
for (const record of records.filter(row => row.tags.includes("dialogue-portrait") || row.logicalPath.includes("portrait"))) {
  const path = game + "/assets/.pokemap-store/" + record.artifact.digest.slice(7) + ".blob";
  hashes.add(createHash("sha256").update(await readFile(path)).digest("hex"));
}
const files = [];
for (const row of selected.filter(row => !bound.has(row.designId))) {
  const hash = createHash("sha256").update(await readFile(row.path)).digest("hex");
  if (!hashes.has(hash)) files.push(row);
}
console.log(JSON.stringify({ stage: "prepared", missingLibraryPortraits: files.length }));
const client = new AuthoringClient();
let opened;
try {
  await client.initialize();
  opened = await client.call("pokemap_workspace", { operation: "open", projectRoot: game });
  let count = 0;
  for (let offset = 0; offset < files.length; offset += 196) {
    const chunk = files.slice(offset, offset + 196);
    const entries = [];
    for (const file of chunk) {
      const staged = await client.call("pokemap_artifact_stage", { sourcePath: file.path, declaredMediaType: "image/png" });
      entries.push({
        artifactHandle: staged.artifactHandle,
        assetId: "portrait-" + file.designId + "-" + file.state + "-v1",
        logicalPath: "assets/characters/portrait-library/" + file.designId + "/" + file.state + "-v1.png",
        tags: ["hgss", "dialogue-portrait", "character-studio", "character-studio:portrait", file.designId, "expression:" + file.state],
        usages: ["portrait-library"]
      });
    }
    const parameters = { entries };
    const read = await client.call("pokemap_workshop", { operation: "read", projectHandle: opened.projectHandle, actionId: "asset.import_batch", parameters, includeDocuments: false });
    const operationId = randomUUID();
    const plan = await client.call("pokemap_plan", { projectHandle: opened.projectHandle, request: {
      requestId: operationId, actionId: "asset.import_batch", actionVersion: 1,
      workspaceHandle: opened.workspaceHandle, parameters, expectedRevision: read.snapshotRevision,
      idempotencyKey: operationId, extensions: read.planExtensions
    } });
    if (!plan.applicable) throw new Error(JSON.stringify(plan));
    const result = await client.call("pokemap_apply", { operation: "apply", projectHandle: opened.projectHandle, planId: plan.planId, operationId });
    count += chunk.length;
    console.log(JSON.stringify({ stage: "applied", actionId: "asset.import_batch", portraitCount: chunk.length, totalImported: count, operationId, receipt: result.receipt }));
  }
  console.log(JSON.stringify({ stage: "complete", libraryPortraitsImported: count }));
} finally {
  if (opened) await client.call("pokemap_workspace", { operation: "close", workspaceHandle: opened.workspaceHandle }).catch(() => {});
  client.close();
}
