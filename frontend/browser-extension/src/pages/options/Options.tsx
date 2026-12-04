import { GlassCard } from "@/src/ui/GlassCard"
import { Shield, Database } from "lucide-react"

export default function Options() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 p-8 md:p-16">
      <div className="max-w-4xl mx-auto space-y-8">
        <header className="space-y-2">
          <h1 className="text-4xl font-bold tracking-tight">
            Odane<span className="text-brand-blue">Guard</span> Settings
          </h1>
          <p className="text-slate-400 text-lg">Manage your security preferences and extension behavior.</p>
        </header>

        <div className="grid md:grid-cols-3 gap-6">
          {/* Sidebar */}
          <div className="space-y-2">
            {["General", "Security Rules", "Notifications", "Account"].map((item, i) => (
              <button
                key={item}
                className={`w-full text-left px-4 py-3 rounded-xl transition-all ${i === 0 ? "bg-brand-blue/10 text-brand-blue border border-brand-blue/20" : "hover:bg-white/5 text-slate-400"}`}
              >
                {item}
              </button>
            ))}
          </div>

          {/* Main Settings Panel */}
          <div className="md:col-span-2 space-y-6">
            <GlassCard className="space-y-6">
              <div className="flex items-center gap-3 pb-4 border-b border-white/10">
                <Shield className="w-6 h-6 text-brand-blue" />
                <h2 className="text-xl font-semibold">Protection Level</h2>
              </div>

              <div className="space-y-4">
                <label className="flex items-center justify-between cursor-pointer group">
                  <div className="space-y-1">
                    <span className="block font-medium text-slate-200 group-hover:text-brand-blue transition-colors">
                      Real-time URL Scanning
                    </span>
                    <span className="block text-sm text-slate-500">Scan every URL visited for known threats</span>
                  </div>
                  <input type="checkbox" defaultChecked className="w-5 h-5 accent-brand-blue" />
                </label>

                <label className="flex items-center justify-between cursor-pointer group">
                  <div className="space-y-1">
                    <span className="block font-medium text-slate-200 group-hover:text-brand-blue transition-colors">
                      Deep Content Analysis
                    </span>
                    <span className="block text-sm text-slate-500">Analyze page text for phishing attempts</span>
                  </div>
                  <input type="checkbox" defaultChecked className="w-5 h-5 accent-brand-blue" />
                </label>
              </div>
            </GlassCard>

            <GlassCard className="space-y-6">
              <div className="flex items-center gap-3 pb-4 border-b border-white/10">
                <Database className="w-6 h-6 text-brand-blue" />
                <h2 className="text-xl font-semibold">Data & Privacy</h2>
              </div>

              <div className="space-y-4">
                <button className="w-full text-left p-3 rounded-lg bg-white/5 hover:bg-white/10 transition-colors border border-white/5 flex justify-between items-center">
                  <span className="text-slate-300">Clear Scan History</span>
                  <span className="text-xs bg-slate-800 px-2 py-1 rounded text-slate-400">12 MB</span>
                </button>
              </div>
            </GlassCard>
          </div>
        </div>
      </div>
    </div>
  )
}
