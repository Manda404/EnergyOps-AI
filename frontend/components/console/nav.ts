import { Activity, Bot, FileText, Gauge, MessageSquareText } from "lucide-react";

export const NAV_ITEMS = [
  { href: "/chat", label: "Assistant", icon: MessageSquareText },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/ops", label: "Operations", icon: Gauge },
  { href: "/history", label: "Historique", icon: Bot },
  { href: "/system", label: "Système", icon: Activity },
];
