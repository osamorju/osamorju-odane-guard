// Mock API service for threat detection

export interface ScanResult {
  safe: boolean
  score: number
  threatType?: "phishing" | "malware" | "suspicious" | null
  details: string
  timestamp: number
}

const MOCK_DELAYS = [800, 1500, 2000]

export const analyzeUrl = async (url: string): Promise<ScanResult> => {
  // Simulate network delay
  const delay = MOCK_DELAYS[Math.floor(Math.random() * MOCK_DELAYS.length)]
  await new Promise((resolve) => setTimeout(resolve, delay))

  const lowerUrl = url.toLowerCase()

  if (lowerUrl.includes("malware") || lowerUrl.includes("hack")) {
    return {
      safe: false,
      score: 10,
      threatType: "malware",
      details: "Detected known malware signature distribution point.",
      timestamp: Date.now(),
    }
  }

  if (lowerUrl.includes("login") || lowerUrl.includes("verify")) {
    // Random chance for demo purposes if it looks like a login page
    const isPhishing = Math.random() > 0.7
    return {
      safe: !isPhishing,
      score: isPhishing ? 25 : 85,
      threatType: isPhishing ? "phishing" : null,
      details: isPhishing
        ? "Suspicious login form detected with mismatched SSL certificate."
        : "Site appears legitimate. SSL certificate is valid.",
      timestamp: Date.now(),
    }
  }

  return {
    safe: true,
    score: 98,
    threatType: null,
    details: "No threats found. Domain has good reputation.",
    timestamp: Date.now(),
  }
}

export const analyzeEmail = async (sender: string, content: string): Promise<ScanResult> => {
  await new Promise((resolve) => setTimeout(resolve, 1500))

  let score = 95
  const riskFactors: string[] = []

  // Check sender
  if (sender.includes("@free-email.com") || sender.match(/[0-9]{4,}/)) {
    score -= 30
    riskFactors.push("Suspicious sender domain or format")
  }

  // Check content keywords
  const urgentKeywords = ["urgent", "immediate action", "suspended", "verify account", "unauthorized"]
  const financialKeywords = ["bank", "payment", "invoice", "irs", "tax refund", "bitcoin"]

  const urgentCount = urgentKeywords.reduce((acc, word) => (content.toLowerCase().includes(word) ? acc + 1 : acc), 0)
  const financialCount = financialKeywords.reduce(
    (acc, word) => (content.toLowerCase().includes(word) ? acc + 1 : acc),
    0,
  )

  if (urgentCount > 0) {
    score -= 20 * urgentCount
    riskFactors.push("High-pressure urgency detected")
  }

  if (financialCount > 0) {
    score -= 15 * financialCount
    riskFactors.push("Financial request or sensitivity detected")
  }

  // Cap score
  score = Math.max(0, Math.min(100, score))
  const isSafe = score > 60

  return {
    safe: isSafe,
    score,
    threatType: isSafe ? null : "phishing",
    details: isSafe
      ? "Email appears legitimate based on content analysis."
      : `Potential phishing detected: ${riskFactors.join(", ")}.`,
    timestamp: Date.now(),
  }
}

export const analyzeText = async (text: string): Promise<ScanResult> => {
  await new Promise((resolve) => setTimeout(resolve, 1200))

  const keywords = ["urgent", "verify account", "password", "bank", "suspend"]
  const riskScore = keywords.reduce((acc, word) => (text.toLowerCase().includes(word) ? acc + 1 : acc), 0)

  if (riskScore >= 2) {
    return {
      safe: false,
      score: 40,
      threatType: "phishing",
      details: "Content contains high-pressure language typical of social engineering.",
      timestamp: Date.now(),
    }
  }

  return {
    safe: true,
    score: 95,
    threatType: null,
    details: "Text content appears safe.",
    timestamp: Date.now(),
  }
}
