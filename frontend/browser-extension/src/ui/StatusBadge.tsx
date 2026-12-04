import { ShieldCheck, ShieldAlert, AlertTriangle } from "lucide-react"
import { cn } from "@/src/utils/cn"

interface StatusBadgeProps {
  status: "safe" | "danger" | "warning" | "neutral"
  text?: string
  large?: boolean
}

export const StatusBadge = ({ status, text, large = false }: StatusBadgeProps) => {
  const styles = {
    safe: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
    danger: "bg-red-500/10 text-red-400 border-red-500/20 animate-pulse-slow",
    warning: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    neutral: "bg-slate-500/10 text-slate-400 border-slate-500/20",
  }

  const icons = {
    safe: ShieldCheck,
    danger: ShieldAlert,
    warning: AlertTriangle,
    neutral: ShieldCheck,
  }

  const Icon = icons[status]

  return (
    <div
      className={cn(
        "flex items-center gap-2 rounded-full border px-3 py-1 backdrop-blur-md w-fit",
        styles[status],
        large && "px-4 py-2 text-lg",
      )}
    >
      <Icon className={cn("w-4 h-4", large && "w-6 h-6")} />
      <span className="font-medium">{text || status.toUpperCase()}</span>
    </div>
  )
}
