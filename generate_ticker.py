import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

# Replace this list with the actual headlines parsed by your existing feed script
headlines = [
    "[ALERT] Critical Zero-Day Patched in Enterprise Firewall",
    "[FR] ANSSI: Nouvelles recommandations Zero Trust 2027",
    "[INTEL] Microsoft Sentinel & Entra ID Threat Report Updated",
    "[CVE] High-Severity RCE Vulnerability Detected in Cloud Edge",
]

# Join headlines with a glowing separator
ticker_text = "   ⚡   ".join([escape(h) for h in headlines])
full_text = f"{ticker_text}   ⚡   {ticker_text}"

# SVG dimensions and timing
width = 900
height = 46
text_width = len(ticker_text) * 8.2  # Rough px estimate for monospace font
duration = max(18, len(ticker_text) // 4)

svg = f'''<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="cyberGlow" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00f0ff"/>
      <stop offset="50%" stop-color="#39ff14"/>
      <stop offset="100%" stop-color="#00f0ff"/>
    </linearGradient>
    <filter id="glow">
      <feGaussianBlur stdDeviation="1.5" result="coloredBlur"/>
      <feMerge>
        <feMergeNode in="coloredBlur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="tickerClip">
      <rect x="135" y="4" width="{width - 145}" height="{height - 8}" rx="4"/>
    </clipPath>
  </defs>

  <!-- Dark AI-themed strip background -->
  <rect width="{width}" height="{height}" rx="8" fill="#090d16" stroke="#1e293b" stroke-width="1.5"/>
  
  <!-- Top & bottom neon accent lines -->
  <line x1="12" y1="2" x2="{width - 12}" y2="2" stroke="url(#cyberGlow)" stroke-width="1.5" opacity="0.7"/>
  <line x1="12" y1="{height - 2}" x2="{width - 12}" y2="{height - 2}" stroke="url(#cyberGlow)" stroke-width="1" opacity="0.4"/>

  <!-- Flashing live badge -->
  <rect x="10" y="10" width="115" height="26" rx="4" fill="#111827" stroke="#00f0ff" stroke-width="1"/>
  <circle cx="24" cy="23" r="4" fill="#ff2a5f" filter="url(#glow)">
    <animate attributeName="opacity" values="1;0.15;1" dur="1.1s" repeatCount="indefinite"/>
  </circle>
  <text x="34" y="27" font-family="Courier New, monospace" font-size="11" font-weight="bold" fill="#00f0ff" letter-spacing="1">
    LIVE INTEL
    <animate attributeName="opacity" values="1;0.6;1" dur="1.8s" repeatCount="indefinite"/>
  </text>

  <!-- Scrolling threat feed text -->
  <g clip-path="url(#tickerClip)">
    <text y="28" font-family="Courier New, monospace" font-size="13" font-weight="bold" fill="#e2e8f0" filter="url(#glow)">
      {full_text}
      <animate attributeName="x" from="150" to="-{int(text_width)}" dur="{duration}s" repeatCount="indefinite"/>
    </text>
  </g>
</svg>'''

with open("ticker.svg", "w", encoding="utf-8") as f:
    f.write(svg)
