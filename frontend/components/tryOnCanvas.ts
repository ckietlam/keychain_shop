export const objects = [
  { name: "Bàn tay", icon: "✋", cm: 18 },
  { name: "Chìa khóa", icon: "🔑", cm: 6 },
  { name: "Cặp quai", icon: "💼", cm: 30 },
  { name: "Túi xách", icon: "👜", cm: 25 },
  { name: "Cặp sách", icon: "🎒", cm: 40 },
];

type Context = CanvasRenderingContext2D;

// Mask the front view in the original 246 × 310 product gallery image.
// Body spans y=89..289. The ring and chain are additional to its length.
export function frontView(image: HTMLImageElement) {
  const cutout = document.createElement("canvas");
  cutout.width = 90;
  cutout.height = 290;
  const ctx = cutout.getContext("2d")!;
  const mask = new Path2D(
    "M44 56 L49 56 L51 90 Q57 90 55 100 L63 105 Q66 111 72 111 Q81 120 76 132 L74 229 Q80 239 73 247 Q81 259 69 261 L61 269 L56 270 L46 289 L33 272 L22 263 Q13 262 16 250 L16 133 Q10 124 19 113 L29 108 L37 100 L42 89 Z",
  );
  mask.moveTo(71, 37);
  mask.arc(46, 37, 25, 0, Math.PI * 2);
  mask.moveTo(67, 37);
  mask.arc(46, 37, 21, 0, Math.PI * 2, true);
  ctx.clip(mask);
  ctx.drawImage(image, 0, 0, 246, 310);
  return cutout;
}

export function referenceScene(
  ctx: Context,
  index: number,
  cm: number,
  measure: boolean,
) {
  const object = objects[index];
  const height = index === 0 ? 190 : index === 1 ? 100 : 260;
  const top = 205 - height / 2;
  ctx.fillStyle = "#ebe6dd";
  ctx.fillRect(0, 0, 480, 436);
  ctx.fillStyle = "#d5cdc2";
  for (let x = 10; x < 480; x += 21)
    for (let y = 10; y < 436; y += 21) ctx.fillRect(x, y, 1, 1);
  ctx.save();
  ctx.shadowColor = "#49331940";
  ctx.shadowBlur = 14;
  ctx.shadowOffsetY = 6;
  if (index === 0) {
    const hand = new Path2D(
      "M183 370V295 Q162 267 165 218 Q167 196 184 209 L187 150 Q190 130 205 145 L208 200 L214 122 Q222 105 232 121 L235 197 L242 120 Q249 103 261 116 L258 199 L269 139 Q280 118 287 139 L278 212 L297 172 Q309 159 314 175 L290 251 Q285 279 266 299 V370Z",
    );
    const gradient = ctx.createLinearGradient(160, 110, 300, 350);
    gradient.addColorStop(0, "#ffdbbb");
    gradient.addColorStop(1, "#e3ac80");
    ctx.fillStyle = gradient;
    ctx.fill(hand);
    ctx.strokeStyle = "#c68655";
    ctx.stroke(hand);
  } else {
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = height + "px 'Segoe UI Emoji',sans-serif";
    const metrics = ctx.measureText(object.icon);
    const factor =
      height /
      (metrics.actualBoundingBoxAscent + metrics.actualBoundingBoxDescent ||
        height);
    ctx.translate(240, top + metrics.actualBoundingBoxAscent * factor);
    ctx.scale(factor, factor);
    ctx.fillText(object.icon, 0, 0);
  }
  ctx.restore();
  if (measure) {
    ctx.save();
    ctx.fillStyle = ctx.strokeStyle = "#10b981";
    ctx.setLineDash([5, 3]);
    const x = index === 0 ? 225 : 60;
    ctx.beginPath();
    ctx.moveTo(x, top);
    ctx.lineTo(x, top + height);
    ctx.stroke();
    for (const y of [top, top + height]) {
      ctx.beginPath();
      ctx.arc(x, y, 4, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
  return height / cm;
}

export async function handDetector() {
  const { HandLandmarker, FilesetResolver } =
    await import("@mediapipe/tasks-vision");
  return HandLandmarker.createFromOptions(
    await FilesetResolver.forVisionTasks("/vision"),
    {
      baseOptions: { modelAssetPath: "/vision/hand_landmarker.task" },
      runningMode: "IMAGE",
      numHands: 1,
    },
  );
}
