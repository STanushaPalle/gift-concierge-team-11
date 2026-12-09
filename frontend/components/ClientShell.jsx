"use client";
import { StoreProvider } from "@/lib/store";
import TopBar from "./TopBar";
import Copilot from "./Copilot";

export default function ClientShell({ children }) {
  return (
    <StoreProvider>
      <TopBar />
      {children}
      <Copilot />
    </StoreProvider>
  );
}
