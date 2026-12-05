"use client";

import React from "react";

import { SipProvider } from "@/components/softphone/SipProvider";

export default function WorkspaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <SipProvider>{children}</SipProvider>;
}
