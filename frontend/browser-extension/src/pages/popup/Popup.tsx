"use client"

import React from "react"
import { Shield, Settings, History, Lock, ExternalLink, Mail } from "lucide-react"
import { GlassCard } from "@/src/ui/GlassCard"
import { Scanner } from "@/src/components/Scanner"
import { EmailScanner } from "@/src/components/EmailScanner"
import { motion } from "framer-motion"
import { cn } from "@/src/utils/cn"

// Navigation tabs
const TABS = [
  { id: "scan", label: "Web Scan", icon: Shield },
  { id: "email", label: "Email", icon: Mail },
  { id: "history", label: "History", icon: History },
  { id: "settings", label: "Settings", icon: Settings },
]

export default function Popup() {
  const [activeTab, setActiveTab] = React.useState("scan")

  return (
    <div className="w-[400px] min-h-[500px] bg-slate-950 text-slate-50 font-sans p-4 relative overflow-hidden">
      {/* Background Ambience */}
      <div className="fixed top-0 left-0 w-full h-full pointer-events-none">
        <div className="absolute -top-20 -left-20 w-64 h-64 bg-brand-blue/20 rounded-full blur-[80px]" />
        <div className="absolute bottom-0 right-0 w-64 h-64 bg-brand-accent/10 rounded-full blur-[80px]" />
      </div>

      {/* Header */}
      <header className="flex items-center justify-between mb-6 relative z-10">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-blue to-brand-accent flex items-center justify-center shadow-lg shadow-brand-blue/20">
            <Lock className="w-5 h-5 text-white" />
          </div>
          <h1 className="font-bold text-xl tracking-tight">
            Odane<span className="text-brand-blue">Guard</span>
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-xs text-emerald-500 font-medium">Protected</span>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative z-10 mb-20">
        {activeTab === "scan" && (
          <div className="space-y-6">
            <div className="text-center space-y-2 mb-8">
              <h2 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
                Web Protection
              </h2>
              <p className="text-slate-400 text-sm">Real-time URL & content analysis.</p>
            </div>

            <Scanner />

            <div className="grid grid-cols-2 gap-3 mt-4">
              <GlassCard className="p-3 flex flex-col items-center justify-center gap-2 hover:bg-white/5 cursor-pointer transition-colors">
                <span className="text-2xl font-bold text-slate-200">124</span>
                <span className="text-xs text-slate-500 uppercase tracking-wider">Scans Today</span>
              </GlassCard>
              <GlassCard className="p-3 flex flex-col items-center justify-center gap-2 hover:bg-white/5 cursor-pointer transition-colors">
                <span className="text-2xl font-bold text-red-400">0</span>
                <span className="text-xs text-slate-500 uppercase tracking-wider">Threats Blocked</span>
              </GlassCard>
            </div>
          </div>
        )}

        {activeTab === "email" && (
          <div className="space-y-6">
            <div className="text-center space-y-2 mb-8">
              <h2 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
                Email Guard
              </h2>
              <p className="text-slate-400 text-sm">Detect phishing and malicious emails.</p>
            </div>

            <EmailScanner />
          </div>
        )}

        {activeTab === "history" && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold mb-4">Recent Scans</h2>
            {[1, 2, 3].map((_, i) => (
              <GlassCard
                key={i}
                className="p-3 flex items-center justify-between group cursor-pointer hover:bg-white/5"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-full bg-emerald-500/10 text-emerald-400">
                    <Shield className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-slate-200">google.com</p>
                    <p className="text-xs text-slate-500">Safe • 2 mins ago</p>
                  </div>
                </div>
                <ExternalLink className="w-4 h-4 text-slate-600 group-hover:text-slate-400 transition-colors" />
              </GlassCard>
            ))}
          </div>
        )}

        {activeTab === "settings" && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold mb-4">Security Preferences</h2>

            <GlassCard className="p-4 flex items-center justify-between">
              <div className="space-y-1">
                <p className="font-medium text-slate-200">Real-time Scanning</p>
                <p className="text-xs text-slate-500">Check URLs automatically</p>
              </div>
              <div className="w-10 h-6 rounded-full bg-brand-blue relative cursor-pointer shadow-lg shadow-brand-blue/20">
                <div className="absolute right-1 top-1 w-4 h-4 rounded-full bg-white shadow-sm" />
              </div>
            </GlassCard>

            <GlassCard className="p-4 flex items-center justify-between">
              <div className="space-y-1">
                <p className="font-medium text-slate-200">Phishing Detection</p>
                <p className="text-xs text-slate-500">Analyze page content</p>
              </div>
              <div className="w-10 h-6 rounded-full bg-brand-blue relative cursor-pointer">
                <div className="absolute right-1 top-1 w-4 h-4 rounded-full bg-white shadow-sm" />
              </div>
            </GlassCard>

            <GlassCard className="p-4 flex items-center justify-between">
              <div className="space-y-1">
                <p className="font-medium text-slate-200">Notifications</p>
                <p className="text-xs text-slate-500">Alert on threats</p>
              </div>
              <div className="w-10 h-6 rounded-full bg-slate-700 relative cursor-pointer">
                <div className="absolute left-1 top-1 w-4 h-4 rounded-full bg-slate-400 shadow-sm" />
              </div>
            </GlassCard>
          </div>
        )}
      </main>

      {/* Bottom Navigation */}
      <div className="absolute bottom-0 left-0 w-full p-4 bg-gradient-to-t from-slate-950 via-slate-950 to-transparent z-20">
        <div className="glass-panel rounded-full p-1 flex justify-between relative">
          {TABS.map((tab) => {
            const Icon = tab.icon
            const isActive = activeTab === tab.id
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={cn(
                  "flex-1 py-3 rounded-full flex items-center justify-center gap-2 text-sm font-medium transition-all duration-300 relative z-10",
                  isActive ? "text-white" : "text-slate-500 hover:text-slate-300",
                )}
              >
                <Icon className={cn("w-5 h-5", isActive && "text-brand-blue")} />
                {isActive && (
                  <motion.span
                    initial={{ opacity: 0, width: 0 }}
                    animate={{ opacity: 1, width: "auto" }}
                    className="overflow-hidden whitespace-nowrap"
                  >
                    {tab.label}
                  </motion.span>
                )}
                {isActive && (
                  <motion.div
                    layoutId="nav-bg"
                    className="absolute inset-0 bg-white/10 rounded-full -z-10 border border-white/5 shadow-inner"
                  />
                )}
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}
