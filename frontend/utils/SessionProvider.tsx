"use client";
import { sessionUserId } from "@/lib/sessionUser";
import { ReactNode, useEffect, useMemo } from "react";
import type { ComponentProps } from "react";
import { SessionProvider, useSession } from "next-auth/react";
import { CartContext, createCart } from "@/app/_zustand/store";
import { useNotificationStore } from "@/app/_zustand/notificationStore";

function AccountCart({ children }: { children: ReactNode }) {
  const { data } = useSession();
  const id = sessionUserId(data);
  const cart = useMemo(() => createCart(id), [id]);

  useEffect(() => {
    useNotificationStore.getState().clearNotifications();
    // Both stores use synchronous localStorage. Only move a guest cart when
    // checkout requested sign-in in this tab, never on a normal account switch.
    cart.persist?.rehydrate();
    if (!id || !cart.persist) return;
    const started = Number(sessionStorage.getItem("guestCheckout"));
    sessionStorage.removeItem("guestCheckout");
    if (!started || Date.now() - started > 30 * 60_000) return;
    const guest = createCart();
    guest.persist.rehydrate();
    for (const item of guest.getState().products) cart.getState().addToCart(item);
    guest.persist.clearStorage();
  }, [cart, id]);

  return <CartContext.Provider value={cart} key={id ? "user:" + id : "guest"}>
    {children}
  </CartContext.Provider>;
}

export default function AuthProvider({ children, session }: ComponentProps<typeof SessionProvider>) {
  return <SessionProvider session={session}>
    <AccountCart>{children}</AccountCart>
  </SessionProvider>;
}
