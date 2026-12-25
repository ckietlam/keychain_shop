import { cookies } from "next/headers";
import { decode, encode } from "next-auth/jwt";
import { nanoid } from "nanoid";
import { getSafeReturnUrl } from "@/lib/utils";

// A short-lived proof of the verified Google email. This is not a session.
const cookieName = "craft3d.google-confirm";
const salt = "craft3d/google-registration/v1";
const maxAge = 180;

export async function confirmExistingGoogle(id: string, email: string) {
  const jar = await cookies();
  const callback = jar.get("__Secure-next-auth.callback-url") ?? jar.get("next-auth.callback-url");
  if (!callback) return true;
  const url = new URL(callback.value, process.env.NEXTAUTH_URL);
  if (url.pathname !== "/register" || url.searchParams.get("google") !== "signup") return true;

  const secret = process.env.NEXTAUTH_SECRET;
  if (!secret) return false;
  const nonce = nanoid();
  const returnUrl = getSafeReturnUrl(url.searchParams.get("returnUrl"));
  const proof = await encode({ secret, salt, maxAge, token: { sub: id, email, nonce, returnUrl } });
  jar.set(cookieName, proof, {
    httpOnly: true, sameSite: "lax", secure: url.protocol === "https:", path: "/", maxAge,
  });
  // Returning a redirect here stops NextAuth before it issues a session.
  return `/register/confirm-google?request=${nonce}`;
}

export async function readGoogleConfirmation(nonce?: string, consume = false) {
  const secret = process.env.NEXTAUTH_SECRET;
  const jar = await cookies();
  const token = jar.get(cookieName)?.value;
  if (!token || !secret || !nonce) return null;
  const proof = await decode({ secret, salt, token }).catch(() => null);
  if (!proof?.sub || !proof.email || proof.nonce !== nonce) return null;
  if (consume) jar.delete(cookieName);
  return {
    id: proof.sub, email: proof.email,
    returnUrl: getSafeReturnUrl(typeof proof.returnUrl === "string" ? proof.returnUrl : "/"),
  };
}
