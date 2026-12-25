// NextAuth's client type omits the database ID added by authOptions.session.
export function sessionUserId(session: { user?: object } | null | undefined) {
  const id = (session?.user as { id?: unknown } | undefined)?.id;
  return typeof id === "string" && id ? id : undefined;
}
