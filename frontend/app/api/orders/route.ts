import { NextRequest } from "next/server";
import { forward } from "@/lib/serverProxy";

export function POST(request: NextRequest) {
  return forward(request, "orders");
}
