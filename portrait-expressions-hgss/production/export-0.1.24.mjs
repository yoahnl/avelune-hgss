import { mkdir, writeFile } from "node:fs/promises";
import { AuthoringClient } from "./authoring-client.mjs";

const qa = "/Users/karim/Library/Caches/AveluneQA/hgss-portraits-0.1.24";
const game = process.env.HGSS_EXPORT_PROJECT_ROOT ?? "/Users/karim/Project/avelune/avelune-hgss/jeu";
const outputPath = "/Users/karim/Desktop/Pokemon.HeartGold.-.0.1.24.-.Expressions.avelunegame";
const client = new AuthoringClient({ projectRoot: game });
let opened;
try {
  await mkdir(qa, { recursive: true });
  await client.initialize();
  opened = await client.call("pokemap_workspace", { operation: "open", projectRoot: game });
  const before = await client.call("pokemap_game_export_profile_read", { projectHandle: opened.projectHandle });
  const profile = { ...before.profile, gameVersion: "0.1.24", description: "Préversion de test avec sept expressions de dialogue par design HGSS, dont l’expression énervée, et une bibliothèque complète de portraits Johto et Kanto hors Zone de Combat." };
  if (profile.gameId !== "private.hgss.bourg-geon") throw new Error("Unexpected game identity");
  const validated = await client.call("pokemap_game_export_profile_validate", { projectHandle: opened.projectHandle, profile });
  const saved = await client.call("pokemap_game_export_profile_save", { projectHandle: opened.projectHandle, profile, expectedProfileRevision: validated.profileRevision, expectedContextRevision: validated.contextRevision });
  await writeFile(qa + "/profile-save.json", JSON.stringify({ before, profile, validated, saved }, null, 2));
  console.log(JSON.stringify({ stage: "export_started", version: profile.gameVersion, outputPath }));
  const result = await client.call("pokemap_game_export", { projectHandle: opened.projectHandle, mode: "localTest", outputPath });
  await writeFile(qa + "/export-receipt.json", JSON.stringify({ exportedAt: new Date().toISOString(), result, profile, validated, profileSave: saved }, null, 2));
  console.log(JSON.stringify({ stage: "complete", result }));
} finally {
  if (opened) await client.call("pokemap_workspace", { operation: "close", workspaceHandle: opened.workspaceHandle }).catch(() => {});
  client.close();
}
