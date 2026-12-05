import { AuthoringClient } from "./authoring-client.mjs";

const client = new AuthoringClient();
try {
  await client.initialize();
  const listed = await client.request("tools/list", {});
  const names = new Set(["pokemap_history"]);
  console.log(JSON.stringify(listed.tools.filter(tool => /recover|validate/.test(tool.name))));
} finally {
  client.close();
}

