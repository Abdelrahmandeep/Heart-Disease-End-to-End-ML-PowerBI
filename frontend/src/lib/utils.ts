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

/**
 * Get K-Means patient segment hex color (separate from Risk_Tier).
 * Labels reflect observed training heart disease rate vs overall train prevalence:
 *   - "Low Risk" (<0.5x)
 *   - "Average Risk A" / "Average Risk B" / "Average Risk C" (0.5x-2.0x)
 *   - "High Risk" (>2.0x)
 */
export function getSegmentHexColor(label: string): string {
  const key = label?.trim().toLowerCase() ?? "";
  if (key.startsWith("low risk")) return "#27AE60";
  if (key === "average risk a") return "#3498DB";
  if (key === "average risk b") return "#F39C12";
  if (key === "average risk c") return "#E67E22";
  if (key.startsWith("average risk")) return "#F39C12";
  if (key.startsWith("high risk")) return "#E74C3C";
  return "#718096";
}

/**
 * Get K-Means patient segment Tailwind text color class (separate from Risk_Tier).
 */
export function getSegmentTextColor(label: string): string {
  const key = label?.trim().toLowerCase() ?? "";
  if (key.startsWith("low risk")) return "text-success";
  if (key === "average risk a") return "text-accent";
  if (key === "average risk b") return "text-warning";
  if (key === "average risk c") return "text-orange-400";
  if (key.startsWith("average risk")) return "text-warning";
  if (key.startsWith("high risk")) return "text-danger";
  return "text-accent";
}
