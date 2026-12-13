const fs = require("node:fs");
fs.cpSync("node_modules/@mediapipe/tasks-vision/wasm", "public/vision", { recursive: true });
