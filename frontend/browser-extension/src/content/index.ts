// Content Script

console.log("OdaneGuard: Content protection active")

// Define global chrome if not present
declare const chrome: any

// Example: Highlight suspicious links
const scanLinks = () => {
  if (typeof document === "undefined") return

  const links = document.querySelectorAll("a")
  links.forEach((link) => {
    const href = link.href.toLowerCase()
    if (href.includes("http:") && !href.includes("https:")) {
      link.style.border = "2px solid red"
      link.title = "OdaneGuard: Unsecured Link"
    }
  })
}

// Run on load
if (typeof window !== "undefined") {
  scanLinks()

  // Listen for messages
  try {
    if (typeof chrome !== "undefined" && chrome.runtime) {
      chrome.runtime.onMessage.addListener((request: any, sender: any, sendResponse: any) => {
        if (request.type === "PING") {
          sendResponse({ status: "active" })
        }
      })
    }
  } catch (e) {
    // Ignore if not in extension context
  }
}

export {}
