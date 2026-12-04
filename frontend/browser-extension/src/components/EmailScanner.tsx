"use client"

import { useState } from "react"
import { GlassCard } from "@/src/ui/GlassCard"
import { analyzeEmail, type ScanResult } from "@/src/services/api"
import { Mail, Loader2, AlertTriangle, CheckCircle, ShieldAlert } from "lucide-react"
import { StatusBadge } from "@/src/ui/StatusBadge"
import { motion, AnimatePresence } from "framer-motion"
import { cn } from "@/src/utils/cn"

export const EmailScanner = () => {
  const [sender, setSender] = useState("")
  const [content, setContent] = useState("")
  const [isScanning, setIsScanning] = useState(false)
  const [result, setResult] = useState<ScanResult | null>(null)

  const handleScan = async () => {
    if (!content) return
    setIsScanning(true)
    setResult(null)

    try {
      const scanResult = await analyzeEmail(sender, content)
      setResult(scanResult)
    } catch (error) {
      console.error(error)
    } finally {
      setIsScanning(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="space-y-4">
        <div className="space-y-2">
          <label className="text-xs font-medium text-slate-400 uppercase tracking-wider ml-1">
            Sender Address (Optional)
          </label>
          <div className="relative">
            <input
              type="text"
              value={sender}
              onChange={(e) => setSender(e.target.value)}
              placeholder="e.g. support@company.com"
              className="glass-input w-full rounded-xl py-3 pl-10 pr-4 text-slate-200 placeholder:text-slate-500"
            />
            <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          </div>
        </div>

        <div className="space-y-2">
          <label className="text-xs font-medium text-slate-400 uppercase tracking-wider ml-1">Email Content</label>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste the email body here..."
            className="glass-input w-full rounded-xl py-3 px-4 text-slate-200 placeholder:text-slate-500 min-h-[120px] resize-none"
          />
        </div>

        <button
          onClick={handleScan}
          disabled={isScanning || !content}
          className="w-full glass-button-primary py-3 rounded-xl text-sm font-bold flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isScanning ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Analyzing Email...
            </>
          ) : (
            <>
              <ShieldAlert className="w-4 h-4" />
              Scan for Phishing
            </>
          )}
        </button>
      </div>

      <AnimatePresence>
        {result && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 10 }}>
            <GlassCard className={cn("border-l-4", result.safe ? "border-l-emerald-500" : "border-l-amber-500")}>
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
                    {result.safe ? "Likely Safe" : "Suspicious Email"}
                  </h3>
                  <p className="text-slate-400 text-xs mt-1">Confidence: {result.score}%</p>
                </div>
                <StatusBadge status={result.safe ? "safe" : "warning"} text={result.safe ? "SAFE" : "PHISHING"} />
              </div>

              <div className="space-y-3">
                <div className="p-3 rounded-lg bg-black/20 border border-white/5 flex gap-3">
                  {result.safe ? (
                    <CheckCircle className="w-5 h-5 text-emerald-500 shrink-0 mt-0.5" />
                  ) : (
                    <AlertTriangle className="w-5 h-5 text-amber-500 shrink-0 mt-0.5" />
                  )}
                  <p className="text-sm text-slate-300 leading-relaxed">{result.details}</p>
                </div>
              </div>
            </GlassCard>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
