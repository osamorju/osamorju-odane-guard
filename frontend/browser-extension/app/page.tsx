import Popup from "@/src/pages/popup/Popup"
import Options from "@/src/pages/options/Options"

export default function Page() {
  return (
    <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center p-8 gap-12 font-sans">
      <div className="text-center space-y-4 max-w-2xl">
        <h1 className="text-4xl font-bold text-white tracking-tight">
          Odane<span className="text-blue-500">Guard</span> Extension
        </h1>
        <p className="text-slate-400">
          This is a preview of the Chrome Extension UI. The codebase generated includes the full Manifest V3 setup ready
          for production.
        </p>
      </div>

      <div className="flex flex-wrap gap-12 justify-center items-start">
        {/* Popup Preview */}
        <div className="space-y-4">
          <h2 className="text-slate-400 text-sm uppercase tracking-wider text-center">Popup Interface (375px)</h2>
          <div className="rounded-xl overflow-hidden shadow-2xl border border-slate-700">
            <Popup />
          </div>
        </div>

        {/* Options Preview */}
        <div className="space-y-4 hidden xl:block">
          <h2 className="text-slate-400 text-sm uppercase tracking-wider text-center">Options Page Interface</h2>
          <div className="w-[800px] h-[600px] rounded-xl overflow-hidden shadow-2xl border border-slate-700 relative scale-75 origin-top">
            <div className="absolute inset-0 bg-slate-950 overflow-auto">
              <Options />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
