import { Bell, BrainCircuit, FolderKanban, KeyRound, ShieldCheck, Sparkles, Users } from "lucide-react";

export const settingsSections = [
  { name: "Profile", icon: Users, description: "Your workspace identity" },
  { name: "Appearance", icon: Sparkles, description: "Theme and motion" },
  { name: "AI providers", icon: KeyRound, description: "Secure API connections" },
  { name: "Notifications", icon: Bell, description: "Choose what appears" },
  { name: "Privacy & security", icon: ShieldCheck, description: "Local data and diagnostics" },
  { name: "Workspace", icon: FolderKanban, description: "Workspace preferences" },
  { name: "Shared memory", icon: BrainCircuit, description: "User-approved context" },
] as const;
