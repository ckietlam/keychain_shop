import { NextRequest, NextResponse } from "next/server";
import { getServerSession } from "next-auth/next";
import { authOptions } from "@/utils/authOptions";

const backendBase = process.env.INTERNAL_API_BASE_URL || "http://localhost:3001";

function isSameOrigin(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  if (origin === null) return true;
  try {
    const source = new URL(origin);
    return source.host === request.headers.get("host") &&
      source.protocol === request.nextUrl.protocol;
  } catch {
    return false;
  }
}

// Callers only supply server-defined or allowlisted Django paths.
export async function forward(request: NextRequest, path: string, requireUser = false) {
  if (!isSameOrigin(request)) {
    return NextResponse.json({ error: "Forbidden origin" }, { status: 403 });
  }

  const session = await getServerSession(authOptions) as { user?: { id?: string } } | null;
  const userId = session?.user?.id;
  if ((requireUser || session) && !userId) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  const headers = new Headers();
  for (const name of ["Content-Type", "Idempotency-Key", "X-Idempotency-Key"]) {
    const value = request.headers.get(name);
    if (value !== null) headers.set(name, value);
  }

  if (userId) {
    const secret = process.env.INTERNAL_API_SECRET;
    if (!secret || secret.trim().length < 16) {
      return NextResponse.json(
        { error: "Internal Server Error", details: "Cấu hình bảo mật máy chủ chưa hoàn thiện." },
        { status: 500 },
      );
    }
    headers.set("x-internal-secret", secret);
    headers.set("x-user-id", userId);
  }

  try {
    const upstream = await fetch(`${backendBase}/api/${path}`, {
      method: request.method,
      headers,
      body: request.method === "GET" ? undefined : await request.arrayBuffer(),
      cache: "no-store",
      redirect: "manual",
    });
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    for (const name of ["Content-Type", "X-Idempotent-Replay", "Retry-After"]) {
      const value = upstream.headers.get(name);
      if (value !== null) responseHeaders.set(name, value);
    }
    return new Response(upstream.body, {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch {
    return NextResponse.json(
      { error: "Bad Gateway", details: "Không thể kết nối tới máy chủ. Vui lòng thử lại." },
      { status: 502 },
    );
  }
}
