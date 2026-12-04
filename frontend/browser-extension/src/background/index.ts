// Background Service Worker

// Define global chrome if not present (for TS compilation in some envs)
declare const chrome: any

try {
  if (typeof chrome !== "undefined" && chrome.runtime) {
    chrome.runtime.onInstalled.addListener(() => {
      console.log("OdaneGuard installed")
      chrome.storage.local.set({
        settings: {
          autoScan: true,
          phishingProtection: true,
          notifications: true,
        },
        history: [],
      })
    })

    // Listen for messages from content scripts or popup
    chrome.runtime.onMessage.addListener((request: any, sender: any, sendResponse: any) => {
      if (request.type === "SCAN_URL_BACKGROUND") {
        sendResponse({ status: "scanning" })
      }
      return true
    })

    // Alarm for periodic checks (optional)
    chrome.alarms.create("healthCheck", { periodInMinutes: 60 })
    chrome.alarms.onAlarm.addListener((alarm: any) => {
      if (alarm.name === "healthCheck") {
        console.log("Performing background health check...")
      }
    })
  }
} catch (e) {
  console.log("Background script running in non-extension environment")
}

export {}
