"use client"

import { useState } from "react"
import { GlassCard } from "@/src/ui/GlassCard"
import { analyzeUrl, analyzeText, type ScanResult } from "@/src/services/api"
import { Search, Loader2 } from "lucide-react"
import { StatusBadge } from "@/src/ui/StatusBadge"
import { motion, AnimatePresence } from "framer-motion"
import { cn } from "@/src/utils/cn"

export const Scanner = () => {
  const [input, setInput] = useState("")
  const [isScanning, setIsScanning] = useState(false)
  const [result, setResult] = useState<ScanResult | null>(null)

  const handleScan = async () => {
    if (!input) return
    setIsScanning(true)
    setResult(null)

    // Determine if input is URL or text
    const isUrl = input.includes(".") && !input.includes(" ")

    try {
      const scanResult = isUrl ? await analyzeUrl(input) : await analyzeText(input)
      setResult(scanResult)
    } catch (error) {
      console.error(error)
    } finally {
      setIsScanning(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="relative">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Enter URL or paste text to scan..."
          className="glass-input w-full rounded-xl py-4 pl-12 pr-32 text-slate-200 placeholder:text-slate-500"
        />
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-500" />
        <button
          onClick={handleScan}
          disabled={isScanning || !input}
          className="absolute right-2 top-1/2 -translate-y-1/2 glass-button-primary px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isScanning ? <Loader2 className="w-4 h-4 animate-spin" /> : "Scan Now"}
        </button>
      </div>

      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
          >
            <GlassCard className={cn("border-l-4", result.safe ? "border-l-emerald-500" : "border-l-red-500")}>
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
                    {result.safe ? "Safe Content" : "Threat Detected"}
                  </h3>
                  <p className="text-slate-400 text-sm mt-1">{new Date(result.timestamp).toLocaleString()}</p>
                </div>
                <StatusBadge status={result.safe ? "safe" : "danger"} text={result.safe ? "SECURE" : "MALICIOUS"} />
              </div>

              <div className="space-y-4">
                <div className="flex items-center gap-4">
                  <div className="flex-1 bg-slate-800/50 rounded-lg h-2 overflow-hidden">
                    <div
                      className={cn(
                        "h-full transition-all duration-1000",
                        result.safe ? "bg-emerald-500" : "bg-red-500",
                      )}
                      style={{ width: `${result.score}%` }}
                    />
                  </div>
                  <span className={cn("font-mono font-bold", result.safe ? "text-emerald-400" : "text-red-400")}>
                    {result.score}/100
                  </span>
                </div>

                <p className="text-slate-300 bg-white/5 p-3 rounded-lg border border-white/5">{result.details}</p>

                {!result.safe && (
                  <div className="flex gap-2">
                    <button className="flex-1 bg-red-500/20 hover:bg-red-500/30 text-red-400 border border-red-500/30 py-2 rounded-lg text-sm transition-colors">
                      Block Access
                    </button>
                    <button className="flex-1 bg-slate-700/50 hover:bg-slate-700 text-slate-300 py-2 rounded-lg text-sm transition-colors">
                      Ignore
                    </button>
                  </div>
                )}
              </div>
            </GlassCard>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
