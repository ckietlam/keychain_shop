"use client";

import { useEffect, useRef, useState } from "react";
import type { Product, ProductVariant } from "@/types/product";
import {
  FaCamera,
  FaRulerCombined,
  FaImage,
  FaSliders,
  FaCameraRotate,
  FaHand,
} from "react-icons/fa6";
import {
  objects,
  frontView,
  handDetector,
  referenceScene,
} from "./tryOnCanvas";
import styles from "./TryOn.module.css";

const descriptions = [
  "Nhỏ gọn • Móc chìa khóa",
  "Cân đối • Vừa tay & túi",
  "Nổi bật • Treo balo, cặp",
];
const center = { x: 0.5, y: 0.54 };

export default function KeychainTryOn({
  config,
  variants,
  selected,
  onSelect,
}: {
  config: NonNullable<Product["tryOn"]>;
  variants: ProductVariant[];
  selected: ProductVariant | null;
  onSelect: (variant: ProductVariant) => void;
}) {
  const [size, setSize] = useState(8);
  const [scale, setScale] = useState(20);
  const [reference, setReference] = useState(false);
  const [photo, setPhoto] = useState<HTMLImageElement | null>(null);
  const [camera, setCamera] = useState(false);
  const [busy, setBusy] = useState(false);
  const [facing, setFacing] = useState<"user" | "environment">("environment");
  const [error, setError] = useState("");
  const [position, setPosition] = useState({ x: 0.5, y: 0.54 });
  const dialog = useRef<HTMLDialogElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const request = useRef(0);
  const photoRequest = useRef(0);
  const variant = variants.find(
    (item) =>
      item.isActive &&
      item.sizeLabel.replace(/\s/g, "").toLowerCase() === size + "cm",
  );

  const [opened, setOpened] = useState(false);
  const [asset, setAsset] = useState<HTMLCanvasElement>();
  const [failed, setFailed] = useState(false);
  const [index, setIndex] = useState(0);
  const [lengths, setLengths] = useState<number[]>(objects.map((o) => o.cm));
  const [measure, setMeasure] = useState(true);
  const [auto, setAuto] = useState(true);
  const [pinned, setPinned] = useState(false);
  const fittedScale = useRef<number | null>(null);
  const [angle, setAngle] = useState(0);
  const [status, setStatus] = useState("");
  const [detector, setDetector] =
    useState<Awaited<ReturnType<typeof handDetector>>>();
  const input = useRef<HTMLInputElement>(null);
  const item = objects[index];
  const cm = lengths[index];
  const tracking =
    opened &&
    !reference &&
    auto &&
    !pinned &&
    index === 0 &&
    !!(photo || camera);
  const dimensions = config.sizes.find((s) => s.length === size)!;

  useEffect(() => {
    if (!opened) return;
    const img = new Image();
    setFailed(false);
    img.onload = () => setAsset(frontView(img));
    img.onerror = () => setFailed(true);
    img.src = config.source;
    return () => {
      img.onload = null;
      img.onerror = null;
      setAsset(undefined);
    };
  }, [opened, config.source]);

  useEffect(() => {
    if (!tracking) return;
    let cancelled = false;
    let model: Awaited<ReturnType<typeof handDetector>> | undefined;
    setStatus("Đang tải nhận diện bàn tay…");
    handDetector()
      .then((result) => {
        if (cancelled) return result.close();
        model = result;
        setDetector(result);
      })
      .catch(() => {
        if (!cancelled)
          setStatus(
            "Không tải được nhận diện tay. Chạm để ghim hoặc tự chỉnh tay.",
          );
      });
    return () => {
      cancelled = true;
      model?.close();
      setDetector(undefined);
    };
  }, [tracking]);

  useEffect(
    () => () => {
      request.current++;
      photoRequest.current++;
      stream.current?.getTracks().forEach((track) => track.stop());
    },
    [],
  );

  useEffect(() => {
    const target = canvas.current;
    const ctx = target?.getContext("2d");
    if (!opened || !ctx || !target) return;
    const { width, height } = target;
    let frame = 0,
      last = -Infinity;
    let hand: { x: number; y: number; length: number } | undefined;
    function paint(now: number) {
      if (!ctx) return;
      ctx.save();
      ctx.scale(2, 2);
      const w = width / 2,
        h = height / 2;
      ctx.fillStyle = "#18181b";
      ctx.fillRect(0, 0, w, h);
      const feed = video.current;
      const source = camera && feed && feed.readyState >= 2 ? feed : photo;
      let unit = scale;
      let x = position.x * w,
        y = position.y * h;
      if (reference) {
        unit = referenceScene(ctx, index, cm, measure);
      } else if (source) {
        const sw =
          source instanceof HTMLVideoElement
            ? source.videoWidth
            : source.naturalWidth;
        const sh =
          source instanceof HTMLVideoElement
            ? source.videoHeight
            : source.naturalHeight;
        const ratio = Math.min(w / sw, h / sh);
        const dw = sw * ratio,
          dh = sh * ratio,
          left = (w - dw) / 2,
          top = (h - dh) / 2;
        ctx.drawImage(source, left, top, dw, dh);
        if (auto) unit = (dh * 0.65) / cm;
        if (auto && index === 0 && pinned && fittedScale.current)
          unit = fittedScale.current / cm;
        if (tracking && detector && now - last > 100) {
          last = now;
          try {
            const points = detector.detect(source).landmarks[0];
            hand = points && {
              x: left + points[9].x * dw,
              y: top + points[9].y * dh,
              length: Math.hypot(
                (points[12].x - points[0].x) * dw,
                (points[12].y - points[0].y) * dh,
              ),
            };
            setStatus(
              hand
                ? "Đã nhận diện bàn tay"
                : "Đưa bàn tay vào camera (hoặc chạm để ghim)",
            );
          } catch {
            last = Infinity;
            setStatus("Không nhận diện được. Chạm để ghim hoặc tự chỉnh tay.");
          }
        }
        if (hand && tracking) {
          fittedScale.current = hand.length;
          x = hand.x;
          unit = hand.length / cm;
          y = hand.y + size * unit * 0.5;
        }
      }
      if (asset && (source || reference)) {
        const length = size * unit;
        const ring = unit * 2.5;
        ctx.translate(x, y);
        if (!reference && !auto) ctx.rotate((angle * Math.PI) / 180);
        ctx.shadowColor = "#0004";
        ctx.shadowBlur = 8;
        const bodyWidth = dimensions.width * unit;
        ctx.drawImage(
          asset,
          13,
          89,
          66,
          201,
          -bodyWidth / 2,
          -length / 2,
          bodyWidth,
          length,
        );
        ctx.drawImage(
          asset,
          20,
          12,
          52,
          77,
          -ring / 2,
          -length / 2 - ring * 1.47,
          ring,
          ring * 1.48,
        );
      }
      ctx.restore();
      if (camera) frame = requestAnimationFrame(paint);
    }
    paint(performance.now());
    return () => cancelAnimationFrame(frame);
  }, [
    opened,
    asset,
    camera,
    photo,
    position,
    reference,
    scale,
    size,
    index,
    cm,
    measure,
    auto,
    angle,
    tracking,
    detector,
    dimensions,
  ]);

  function stopCamera() {
    request.current++;
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    if (video.current) video.current.srcObject = null;
    setCamera(false);
    setBusy(false);
  }

  async function startCamera(direction = facing) {
    stopCamera();
    photoRequest.current++;
    setError("");
    setBusy(true);
    resetPosition();
    const attempt = request.current;
    try {
      const feed = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: direction },
        audio: false,
      });
      if (
        attempt !== request.current ||
        !dialog.current?.open ||
        !video.current
      ) {
        feed.getTracks().forEach((track) => track.stop());
        return;
      }
      stream.current = feed;
      video.current.srcObject = feed;
      await video.current.play();
      if (attempt === request.current) setCamera(true);
    } catch {
      if (attempt === request.current) {
        stopCamera();
        setError(
          "Không thể khởi động Camera (cần kết nối HTTPS hoặc localhost). Bạn có thể tải ảnh nền để ướm thử.",
        );
      }
    } finally {
      if (attempt === request.current) setBusy(false);
    }
  }

  function loadPhoto(file?: File) {
    if (!file) return;
    if (
      !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
      file.size > 10 * 1024 * 1024
    ) {
      setError("Chọn ảnh JPG, PNG hoặc WebP tối đa 10 MB.");
      return;
    }
    stopCamera();
    const attempt = ++photoRequest.current;
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      URL.revokeObjectURL(url);
      if (attempt === photoRequest.current && dialog.current?.open) {
        setPhoto(image);
        resetPosition();
        setError("");
      }
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      if (attempt === photoRequest.current)
        setError("Không thể đọc ảnh đã chọn.");
    };
    image.src = url;
  }

  function move(event: React.PointerEvent<HTMLCanvasElement>) {
    const b = event.currentTarget.getBoundingClientRect();
    setPinned(true);
    setPosition({
      x: Math.min(1, Math.max(0, (event.clientX - b.left) / b.width)),
      y: Math.min(1, Math.max(0, (event.clientY - b.top) / b.height)),
    });
  }
  function resetPosition() {
    fittedScale.current = null;
    setPosition(center);
    setPinned(false);
  }
  function resize(delta: number) {
    setLengths(
      lengths.map((n, i) =>
        i === index ? Math.max(1, Math.min(100, n + delta)) : n,
      ),
    );
  }
  const Icon = reference ? FaRulerCombined : FaCamera;
  return (
    <>
      <button
        type="button"
        className="mt-4 w-full rounded-xl bg-gradient-to-r from-[#e36d51] to-[#ca593f] px-5 py-3 font-bold text-white shadow-md"
        onClick={() => {
          const initial = parseInt(selected?.sizeLabel ?? "", 10);
          setSize(config.sizes.some((s) => s.length === initial) ? initial : 8);
          setOpened(true);
          setReference(false);
          resetPosition();
          dialog.current?.showModal();
        }}
      >
        Ướm thử Camera &amp; So sánh kích thước 6 / 8 / 10cm
      </button>
      <dialog
        ref={dialog}
        className={styles.modal}
        aria-labelledby="try-on-title"
        onClose={() => {
          stopCamera();
          photoRequest.current++;
          setOpened(false);
          setPhoto(null);
          setError("");
        }}
      >
        <header>
          <i>
            <Icon />
          </i>
          <div className="flex-1">
            <h2 id="try-on-title">AR Commerce &amp; Virtual Try-On</h2>
            <p>Ướm thử qua Camera, xem 3D AR hoặc so sánh kích thước 1:1</p>
          </div>
          <div className={styles.tabs}>
            <button
              aria-pressed={!reference}
              onClick={() => {
                setReference(false);
                resetPosition();
              }}
            >
              <FaCamera />
              Camera
            </button>
            <button
              aria-pressed={reference}
              onClick={() => {
                stopCamera();
                setReference(true);
                resetPosition();
              }}
            >
              <FaRulerCombined />
              Tỷ lệ 1:1
            </button>
          </div>
          <button
            aria-label="Đóng ướm thử"
            onClick={() => dialog.current?.close()}
          >
            ✕
          </button>
        </header>
        <div className={styles.grid}>
          <section>
            <div className={styles.objects}>
              {objects.map((o, i) => (
                <button
                  key={o.name}
                  title={o.name}
                  aria-pressed={index === i}
                  onClick={() => {
                    setIndex(i);
                    resetPosition();
                  }}
                >
                  <span>
                    {o.icon} {o.name}
                  </span>
                </button>
              ))}
            </div>
            {!reference && (
              <>
                <div className={styles.box}>
                  <div className={styles.tabs}>
                    <button
                      aria-pressed={auto}
                      onClick={() => {
                        setAuto(true);
                        resetPosition();
                      }}
                    >
                      <FaHand />
                      Tự động ướm vừa
                    </button>
                    <button aria-pressed={!auto} onClick={() => setAuto(false)}>
                      <FaSliders />
                      Tự chỉnh tay
                    </button>
                  </div>
                  <p role="status">
                    {auto
                      ? pinned
                        ? "Đã ghim. Bấm Tự động ướm vừa để đặt lại."
                        : (tracking && status) ||
                          (index === 0
                            ? "Đưa bàn tay vào camera (hoặc chạm để ghim)"
                            : "Căn vật vào 65% chiều cao ảnh rồi chạm để ghim")
                      : "Kéo móc khóa và điều chỉnh tỷ lệ, góc xoay."}
                  </p>
                </div>
                <div className={styles.actions}>
                  <button
                    disabled={busy}
                    onClick={() => (camera ? stopCamera() : void startCamera())}
                  >
                    <FaCamera />
                    {camera ? "Tắt Camera" : "Bật Camera"}
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => {
                      const next = facing === "user" ? "environment" : "user";
                      setFacing(next);
                      if (camera) void startCamera(next);
                    }}
                  >
                    <FaCameraRotate />
                    {facing === "user" ? "Cam trước" : "Cam sau"}
                  </button>
                  <button onClick={() => input.current?.click()}>
                    <FaImage />
                    Tải ảnh nền
                  </button>
                  <input
                    hidden
                    ref={input}
                    aria-label="Tải ảnh nền"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={(e) => {
                      loadPhoto(e.target.files?.[0]);
                      e.target.value = "";
                    }}
                  />
                  <button
                    className={styles.accent}
                    disabled={!asset || (!camera && !photo)}
                    onClick={() => {
                      const a = document.createElement("a");
                      a.href = canvas.current!.toDataURL("image/png");
                      a.download = "craft3d-uom-thu.png";
                      a.click();
                    }}
                  >
                    <FaCamera />
                    Chụp ảnh ướm thử
                  </button>
                </div>
              </>
            )}
            <video ref={video} hidden muted playsInline />
            {failed && (
              <p role="alert">Không tải được ảnh móc khóa của sản phẩm.</p>
            )}
            {error && !reference && (camera || photo) && (
              <p role="alert">{error}</p>
            )}
            <div className={styles.scene}>
              <canvas
                ref={canvas}
                width={960}
                height={reference ? 872 : 792}
                aria-label="Ảnh ướm thử móc khóa"
                onPointerDown={(e) => {
                  e.currentTarget.setPointerCapture(e.pointerId);
                  move(e);
                }}
                onPointerMove={(e) => {
                  if (e.currentTarget.hasPointerCapture(e.pointerId)) move(e);
                }}
              />
              {reference ? (
                <>
                  <button onClick={() => setMeasure(!measure)}>
                    <FaRulerCombined />
                    {measure ? "Ẩn" : "Hiện"} kích thước
                  </button>
                  <b>
                    {item.name} chuẩn: Dài {cm} cm
                  </b>
                </>
              ) : (
                <>
                  <b>
                    {auto ? "Auto-Fit" : "Tự chỉnh"} • Size {size} cm
                  </b>
                  {!camera && !photo && (
                    <div>
                      {error ? (
                        <span role="alert">{error}</span>
                      ) : busy ? (
                        "Đang mở camera…"
                      ) : (
                        "Bật Camera hoặc tải ảnh nền để ướm thử."
                      )}
                      <button
                        className={styles.accent}
                        onClick={() => input.current?.click()}
                      >
                        Chọn ảnh bàn tay / balo từ máy
                      </button>
                    </div>
                  )}
                </>
              )}
            </div>
            {!reference && (
              <div className={styles.box}>
                {auto ? (
                  <>
                    Chiều cao thật của{" "}
                    <strong>
                      {item.icon} {item.name} ({item.cm}cm)
                    </strong>
                    <button
                      aria-label="Giảm chiều cao"
                      onClick={() => resize(-1)}
                    >
                      −
                    </button>
                    {cm} cm
                    <button
                      aria-label="Tăng chiều cao"
                      onClick={() => resize(1)}
                    >
                      +
                    </button>
                    <button
                      className={styles.link}
                      onClick={() => setAuto(false)}
                    >
                      Chuyển sang Tự chỉnh tay
                    </button>
                  </>
                ) : (
                  <>
                    <label>
                      Điều chỉnh tỷ lệ{" "}
                      <input
                        type="range"
                        min={2}
                        max={40}
                        value={scale}
                        onChange={(e) => setScale(+e.target.value)}
                      />
                    </label>
                    <label>
                      Góc xoay{" "}
                      <input
                        type="range"
                        min={-180}
                        max={180}
                        value={angle}
                        onChange={(e) => setAngle(+e.target.value)}
                      />
                    </label>
                  </>
                )}
              </div>
            )}
          </section>
          <aside>
            <h3>
              <FaRulerCombined /> CHỌN KÍCH THƯỚC MÓC KHÓA
            </h3>
            {config.sizes.map(({ length, width }, i) => (
              <button
                key={length}
                aria-pressed={size === length}
                className={styles.card}
                onClick={() => setSize(length)}
              >
                <strong>
                  {length} cm {length === 8 && <small>Phổ biến</small>}
                </strong>
                <p>{descriptions[i]}</p>
                <span>
                  Thân thẻ: {length} × {width} cm
                </span>
              </button>
            ))}
            <p>
              Mẹo: Chạm hoặc giữ chuột kéo móc khóa trực tiếp trên hình để đặt
              vào vị trí bạn muốn.
            </p>
            <footer>
              <button
                disabled={
                  !variant || (!variant.allowPreorder && variant.stock <= 0)
                }
                onClick={() => {
                  if (variant) onSelect(variant);
                  dialog.current?.close();
                }}
              >
                Chọn kích thước {size} cm
              </button>
              {(!variant || (!variant.allowPreorder && variant.stock <= 0)) && (
                <p>Kích thước này chỉ có thể xem thử.</p>
              )}
            </footer>
          </aside>
        </div>
      </dialog>
    </>
  );
}
