"use client";

import { useSyncExternalStore } from "react";

import { resolvedTheme, subscribeTheme, type Theme } from "@/lib/theme";

export function useTheme(): Theme {
  return useSyncExternalStore(subscribeTheme, resolvedTheme, () => "light");
}
