import fs from "node:fs";
import path from "node:path";
import { defineConfig } from "vite";

function localFilePlugin() {
  return {
    name: "bodypaint-local-file",
    configureServer(server) {
      server.middlewares.use("/__bodypaint_file", (req, res) => {
        const url = new URL(req.url ?? "", "http://bodypaint.local");
        const rawPath = url.searchParams.get("path") ?? "";
        const filePath = path.resolve(rawPath);
        if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
          res.statusCode = 404;
          res.end("Not found");
          return;
        }
        res.setHeader("Content-Type", contentType(filePath));
        fs.createReadStream(filePath).pipe(res);
      });
    },
  };
}

function contentType(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  if (ext === ".json") return "application/json";
  if (ext === ".glb") return "model/gltf-binary";
  if (ext === ".png") return "image/png";
  return "application/octet-stream";
}

export default defineConfig({
  plugins: [localFilePlugin()],
});
