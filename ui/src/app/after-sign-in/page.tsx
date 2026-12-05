import { redirect } from "next/navigation";

import { getServerAccessToken, getServerUser } from "@/lib/auth/server";

export const dynamic = "force-dynamic";

export default async function AfterSignInPage() {
  const accessToken = await getServerAccessToken();
  if (accessToken) {
    redirect("/dashboard");
  }

  const user = await getServerUser();
  if (user) {
    redirect("/dashboard");
  }

  redirect("/auth/login");
}
