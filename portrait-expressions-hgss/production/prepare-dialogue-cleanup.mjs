import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";

const root = new URL(".", import.meta.url);
const plans = JSON.parse(await readFile(new URL("all-dialogue-plan.json", root), "utf8"));
const receipts = JSON.parse(await readFile(new URL("dialogue-resume-receipts.json", root), "utf8"));
const applied = new Set(receipts.filter(item => ["applied", "already_applied"].includes(item.stage)).map(item => item.dialogueId));
const stripPortraits = source => source.replace(/^[ \t]*<<portrait [^\n]+>>\n/gm, "");
const cleanHeaders = source => source.replace(/^[ \t]*<<portrait [^\n]+>>\n(?=[ \t]*---[ \t]*(?:\r?\n|$))/gm, "");
const corrected = [];
const cleanup = [];
const conflicts = [];

for (const plan of plans) {
  const source = cleanHeaders(plan.source);
  const additions = plan.additions.filter(item => !["---", "==="].includes(item.text.trim()));
  if (stripPortraits(source) !== stripPortraits(plan.beforeSource)) throw new Error("Dialogue text changed: " + plan.dialogueId);
  corrected.push({ ...plan, source, additions, states: additions.map(item => item.state) });
  if (!applied.has(plan.dialogueId) || source === plan.source) continue;
  const current = await readFile(plan.path, "utf8");
  if (current === source) continue;
  if (current !== plan.source) {
    conflicts.push({ dialogueId: plan.dialogueId, reason: "The current source differs from the applied plan." });
    continue;
  }
  cleanup.push({
    dialogueId: plan.dialogueId,
    path: plan.path,
    beforeSha256: createHash("sha256").update(current).digest("hex"),
    beforeSource: current,
    source,
    states: [],
    additions: [],
    removedMetadataCommands: plan.additions.length - additions.length
  });
}

const section = process.argv[2];
const offset = Number(process.argv[3] ?? 0);
const limit = Number(process.argv[4] ?? 20);
const result = { corrected, cleanup, conflicts };
console.log(JSON.stringify(section ? result[section].slice(offset, offset + limit) : { corrected: corrected.length, cleanup: cleanup.length, conflicts }));
