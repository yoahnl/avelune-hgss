import { readFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";
import { AuthoringClient } from "./authoring-client.mjs";

const root = "/Users/karim/Project/avelune/avelune-hgss/portrait-expressions-hgss/production";
const designFilter = process.argv.includes("--design") ? process.argv[process.argv.indexOf("--design") + 1] : null;
const assetVersion = process.argv.includes("--asset-version") ? process.argv[process.argv.indexOf("--asset-version") + 1] : "v1";
const manifest = process.argv.includes("--manifest") ? process.argv[process.argv.indexOf("--manifest") + 1] : root + "/approved-portraits.json";
const files = JSON.parse(await readFile(manifest, "utf8")).filter(file => !designFilter || file.designId === designFilter);
const ledger = JSON.parse(await readFile(root + "/production-ledger.json", "utf8"));
const client = new AuthoringClient();
const previewOnly = process.argv.includes("--preview");
let opened;
let count = 0;

async function plan(actionId, parameters) {
  const read = await client.call("pokemap_workshop", {
    operation: "read", projectHandle: opened.projectHandle, actionId, parameters, includeDocuments: false
  });
  const operationId = randomUUID();
  const result = await client.call("pokemap_plan", {
    projectHandle: opened.projectHandle,
    request: {
      requestId: operationId, actionId, actionVersion: 1,
      workspaceHandle: opened.workspaceHandle, parameters,
      expectedRevision: read.snapshotRevision, idempotencyKey: operationId,
      extensions: read.planExtensions
    }
  });
  if (result.applicable === false) throw new Error("Plan is not applicable: " + JSON.stringify(result));
  return { result, operationId };
}

async function mutate(actionId, parameters) {
  const planned = await plan(actionId, parameters);
  const result = await client.call("pokemap_apply", {
    operation: "apply", projectHandle: opened.projectHandle,
    planId: planned.result.planId, operationId: planned.operationId
  });
  const receipt = result.receipt;
  if (receipt?.actionId && receipt.actionId !== actionId) throw new Error("Unexpected receipt action");
  count += 1;
  console.log(JSON.stringify({
    stage: "applied", actionId, characterId: parameters.characterId ?? parameters.binding?.characterId,
    state: parameters.portraitStateId ?? parameters.binding?.portraitStateId,
    assetId: parameters.assetId, operationId: planned.operationId,
    receiptId: receipt?.receiptId ?? null
  }));
  await new Promise(resolve => setTimeout(resolve, 1200));
}

try {
  await client.initialize();
  opened = await client.call("pokemap_workspace", {
    operation: "open", projectRoot: "/Users/karim/Project/avelune/avelune-hgss/jeu"
  });
  if (!previewOnly && !process.argv.includes("--existing-states")) {
    try {
      await mutate("characterStudio.portraitState.create", { displayName: "Énervé" });
    } catch (error) {
      if (!String(error).includes("portrait_state.id_conflict")) throw error;
      console.log(JSON.stringify({ stage: "existing_state", id: "enerve" }));
    }
  }
  for (const file of files) {
    const bindings = ledger.bindings.filter(binding => binding.designId === file.designId);
    if (bindings.length === 0) {
      if (process.argv.includes("--bound-only")) continue;
      throw new Error("No existing character binding: " + file.designId);
    }
    const first = bindings[0].characterId;
    const staged = await client.call("pokemap_artifact_stage", {
      sourcePath: file.path, declaredMediaType: "image/png"
    });
    const assetId = "portrait-" + file.designId + "-" + file.state + "-" + assetVersion;
    const parameters = {
      artifactHandle: staged.artifactHandle, assetId,
      logicalPath: "assets/characters/" + first + "/portrait-" + file.state + "-" + assetVersion + ".png",
      mediaKind: "portrait", tags: ["hgss", "dialogue-portrait", "expressions-20261127"],
      binding: { kind: "portrait", characterId: first, portraitStateId: file.state, fitMode: "contain" }
    };
    if (previewOnly) {
      const planned = await plan("characterStudio.asset.import", parameters);
      console.log(JSON.stringify({ stage: "preview", parameters, planned: planned.result }));
      break;
    }
    await mutate("characterStudio.asset.import", parameters);
    for (const binding of bindings.slice(1)) {
      await mutate("characterStudio.character.portrait.assign", {
        characterId: binding.characterId, portraitStateId: file.state, assetId, fitMode: "contain"
      });
    }
  }
  console.log(JSON.stringify({ stage: "complete", mutations: count }));
} finally {
  if (opened?.workspaceHandle) await client.call("pokemap_workspace", { operation: "close", workspaceHandle: opened.workspaceHandle }).catch(() => {});
  client.close();
}

