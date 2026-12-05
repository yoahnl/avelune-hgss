import { AuthoringClient } from "./authoring-client.mjs";
const client = new AuthoringClient();
let opened;
try {
  await client.initialize();
  opened = await client.call("pokemap_workspace", { operation: "open", projectRoot: "/Users/karim/Project/avelune/avelune-hgss/jeu" });
  const staged = await client.call("pokemap_artifact_stage", { sourcePath: "/Users/karim/Project/avelune/avelune-hgss/portrait-expressions-hgss/production/approved/portraits/hgss-design-352/neutre.png", declaredMediaType: "image/png" });
  const parameters = { artifactHandle: staged.artifactHandle, assetId: "portrait-hgss-design-352-neutre-v1", logicalPath: "assets/characters/hgss-albert/portrait-neutre.png", mediaKind: "portrait", tags: ["hgss", "dialogue-portrait"], binding: { kind: "portrait", characterId: "hgss-albert", portraitStateId: "neutre", fitMode: "contain" } };
  const read = await client.call("pokemap_workshop", { operation: "read", projectHandle: opened.projectHandle, actionId: "characterStudio.asset.import", parameters, includeDocuments: false });
  console.log(JSON.stringify({ opened, staged, read }));
} finally {
  if (opened?.workspaceHandle) await client.call("pokemap_workspace", { operation: "close", workspaceHandle: opened.workspaceHandle }).catch(() => {});
  client.close();
}

