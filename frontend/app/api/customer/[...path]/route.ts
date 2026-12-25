import { NextRequest, NextResponse } from "next/server";
import { forward } from "@/lib/serverProxy";

async function proxy(request: NextRequest) {
  const path = request.nextUrl.pathname.slice("/api/customer/".length);
  const target = `${request.method} ${path}`;
  if (/^POST payments\/sepay\/(checkout-session|status\/[\w-]+)$/.test(target)) {
    // A guest must still prove the contact information in the request body.
    return forward(request, path);
  }
  if (/^GET orders\/[\w-]+$/.test(target) ||
      /^POST orders\/[\w-]+\/customer-action$/.test(target) ||
      /^GET notifications\/[\w-]+(\/unread-count)?$/.test(target) ||
      /^(PUT|DELETE) notifications\/[\w-]+$/.test(target) ||
      target === "POST notifications/mark-read") {
    const query = request.method === "GET" && path.startsWith("notifications/")
      ? request.nextUrl.search : "";
    return forward(request, path + query, true);
  }
  return NextResponse.json({ error: "Not found" }, { status: 404 });
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as DELETE };
