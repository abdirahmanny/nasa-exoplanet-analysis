import { copyFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
const at = (path) => fileURLToPath(new URL(path, import.meta.url));
mkdirSync(at("../public/"), { recursive:true });
copyFileSync(at("../../data/published/bundle.json.gz"), at("../public/atlas-bundle.json.gz"));
