"use client"

import type React from "react"
import { cn } from "@/src/utils/cn"
import { motion } from "framer-motion"

interface GlassCardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode
  hoverEffect?: boolean
}

export const GlassCard = ({ children, className, hoverEffect = false, ...props }: GlassCardProps) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn(
        "glass-panel rounded-2xl p-6",
        hoverEffect && "hover:bg-slate-800/50 transition-colors duration-300",
        className,
      )}
      {...props}
    >
      {children}
    </motion.div>
  )
}
