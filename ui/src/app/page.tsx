import { redirect } from "next/navigation";

import { getServerAccessToken, getServerAuthProvider, getServerUser } from "@/lib/auth/server";

export const dynamic = "force-dynamic";

export default async function Home() {
  const authProvider = await getServerAuthProvider();

  if (authProvider === "local") {
    const accessToken = await getServerAccessToken();
    if (accessToken) {
      redirect("/dashboard");
    }
    redirect("/auth/login");
  }

  const user = await getServerUser();
  if (user) {
    redirect("/dashboard");
  }

  redirect("/auth/login");
}
