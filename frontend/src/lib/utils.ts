import { clsx, type ClassValue } from "clsx";

/**
 * Utility to merge Tailwind classes conditionally.
 * Usage: cn("base-class", condition && "conditional-class")
 */
export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}

/**
 * Format a number with comma separators.
 */
export function formatNumber(num: number): string {
  return num.toLocaleString();
}

/**
 * Format a percentage value.
 */
export function formatPercentage(value: number, decimals = 1): string {
  return `${(value * 100).toFixed(decimals)}%`;
}

/**
 * Get risk tier color class.
 */
export function getRiskColor(tier: string): string {
  switch (tier?.toLowerCase()) {
    case "low":
      return "text-success";
    case "medium":
      return "text-warning";
    case "high":
      return "text-danger";
    case "critical":
      return "text-critical";
    default:
      return "text-text-secondary";
  }
}

/**
 * Get risk tier background class.
 */
export function getRiskBgColor(tier: string): string {
  switch (tier?.toLowerCase()) {
    case "low":
      return "bg-success/10 border-success/30";
    case "medium":
      return "bg-warning/10 border-warning/30";
    case "high":
      return "bg-danger/10 border-danger/30";
    case "critical":
      return "bg-critical/10 border-critical/30";
    default:
      return "bg-white/5 border-border";
  }
}
