// Serve local product URLs through the same origin, including next/image requests.
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ filename: string }> },
) {
  const { filename } = await params;
  if (!/^[a-f0-9-]+\.(png|jpe?g|webp)$/i.test(filename)) {
    return new Response(null, { status: 404 });
  }

  const base = process.env.INTERNAL_API_BASE_URL || "http://127.0.0.1:3001";
  try {
    const image = await fetch(`${base.replace(/\/$/, "")}/uploads/products/${filename}`, {
      cache: "no-store",
      redirect: "error",
    });
    const mime = image.headers.get("content-type") || "";
    if (!image.ok || !/^image\/(png|jpeg|webp)$/.test(mime)) {
      await image.body?.cancel();
      return new Response(null, { status: image.status === 404 ? 404 : 502 });
    }
    return new Response(image.body, {
      headers: { "Content-Type": mime, "X-Content-Type-Options": "nosniff" },
    });
  } catch {
    return new Response(null, { status: 502 });
  }
}
