import { readdir, readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { Script } from "node:vm";

const workspace = dirname(dirname(fileURLToPath(import.meta.url)));
const web = join(workspace, "modules", "agent-4-ui");
const chunks = join(web, ".next", "static", "chunks");
const files = (await readdir(chunks, { recursive: true }))
  .filter((file) => file.endsWith(".js"))
  .map((file) => join(chunks, file));
if (files.length === 0) throw new Error("No compiled browser chunks");
files.push(join(web, "node_modules", "cesium", "Build", "Cesium", "Cesium.js"));
for (const file of files) {
  new Script(await readFile(file, "utf8"), { filename: file });
}
console.log(`Parsed ${files.length} browser scripts`);

