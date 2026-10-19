import { useState } from "react";

const COLORS = {
  bg: "#0B0E11",
  surface: "#141921",
  surfaceHover: "#1A2230",
  card: "#171E28",
  cardBorder: "#1E2A3A",
  accent: "#00D4AA",
  accentDim: "rgba(0,212,170,0.12)",
  warn: "#F5A623",
  warnDim: "rgba(245,166,35,0.12)",
  fail: "#EF4444",
  failDim: "rgba(239,68,68,0.12)",
  gray: "#6B7A8D",
  grayDim: "rgba(107,122,141,0.15)",
  text: "#E8ECF1",
  textMuted: "#8B97A8",
  textDim: "#4A5568",
  gold: "#D4A843",
};

const screens = ["Home", "Overview", "Metrics", "Valuation", "Screener"];

// ─── Traffic Light Badge ───
function Badge({ status, label, size = "md" }) {
  const map = {
    pass: { bg: COLORS.accentDim, color: COLORS.accent, icon: "✓" },
    watch: { bg: COLORS.warnDim, color: COLORS.warn, icon: "!" },
    fail: { bg: COLORS.failDim, color: COLORS.fail, icon: "✗" },
    na: { bg: COLORS.grayDim, color: COLORS.gray, icon: "?" },
  };
  const s = map[status] || map.na;
  const px = size === "sm" ? "6px 10px" : "8px 16px";
  const fs = size === "sm" ? 11 : 13;
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 6,
      background: s.bg, color: s.color, padding: px,
      borderRadius: 20, fontSize: fs, fontWeight: 600,
      fontFamily: "'DM Mono', monospace", letterSpacing: 0.5,
    }}>
      <span style={{ fontSize: fs + 2 }}>{s.icon}</span> {label}
    </span>
  );
}

// ─── Tooltip ───
function Tip({ text, children }) {
  const [show, setShow] = useState(false);
  return (
    <span style={{ position: "relative", display: "inline-flex", alignItems: "center" }}
      onMouseEnter={() => setShow(true)} onMouseLeave={() => setShow(false)}>
      {children}
      <span style={{
        marginLeft: 5, width: 16, height: 16, borderRadius: "50%",
        background: COLORS.cardBorder, color: COLORS.textMuted,
        display: "inline-flex", alignItems: "center", justifyContent: "center",
        fontSize: 10, cursor: "help", fontWeight: 700,
      }}>?</span>
      {show && (
        <span style={{
          position: "absolute", bottom: "calc(100% + 8px)", left: "50%",
          transform: "translateX(-50%)", background: "#253040",
          color: COLORS.text, padding: "10px 14px", borderRadius: 8,
          fontSize: 12, lineHeight: 1.5, width: 240, zIndex: 99,
          boxShadow: "0 8px 32px rgba(0,0,0,0.4)",
          border: `1px solid ${COLORS.cardBorder}`,
          fontFamily: "'IBM Plex Sans', sans-serif", fontWeight: 400,
        }}>{text}</span>
      )}
    </span>
  );
}

// ─── Metric Card ───
function MetricCard({ title, value, sub, status, tooltip, sparkData }) {
  return (
    <div style={{
      background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
      borderRadius: 12, padding: "20px 22px", flex: "1 1 220px",
      minWidth: 200, position: "relative", overflow: "hidden",
      transition: "border-color 0.2s",
    }}>
      {/* Subtle top accent line */}
      <div style={{
        position: "absolute", top: 0, left: 0, right: 0, height: 2,
        background: status === "pass" ? COLORS.accent :
          status === "watch" ? COLORS.warn :
          status === "fail" ? COLORS.fail : COLORS.gray,
        opacity: 0.6,
      }} />
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
        <Tip text={tooltip}>
          <span style={{ fontSize: 12, color: COLORS.textMuted, fontWeight: 500, textTransform: "uppercase", letterSpacing: 1.2, fontFamily: "'DM Mono', monospace" }}>
            {title}
          </span>
        </Tip>
        <Badge status={status} label={status === "pass" ? "Pass" : status === "watch" ? "Watch" : status === "fail" ? "Fail" : "N/A"} size="sm" />
      </div>
      <div style={{ fontSize: 28, fontWeight: 700, color: COLORS.text, fontFamily: "'Space Grotesk', 'DM Mono', monospace", marginBottom: 4 }}>
        {value}
      </div>
      {sub && <div style={{ fontSize: 12, color: COLORS.textMuted }}>{sub}</div>}
      {/* Mini spark area */}
      {sparkData && (
        <svg viewBox="0 0 120 30" style={{ width: "100%", height: 30, marginTop: 10 }}>
          <polyline
            points={sparkData.map((v, i) => `${(i / (sparkData.length - 1)) * 120},${30 - v * 30}`).join(" ")}
            fill="none"
            stroke={status === "pass" ? COLORS.accent : status === "watch" ? COLORS.warn : COLORS.fail}
            strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
            opacity="0.6"
          />
        </svg>
      )}
    </div>
  );
}

// ─── Screen: Home ───
function HomeScreen({ onAnalyze }) {
  const [ticker, setTicker] = useState("");
  const examples = ["AAPL", "MSFT", "GOOGL", "JNJ", "KO", "BRK-B"];
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", minHeight: "70vh", textAlign: "center" }}>
      <div style={{ fontSize: 11, color: COLORS.accent, fontFamily: "'DM Mono', monospace", letterSpacing: 3, textTransform: "uppercase", marginBottom: 16 }}>
        Rule #1 & Graham Analysis
      </div>
      <h1 style={{ fontSize: 48, fontWeight: 800, color: COLORS.text, margin: 0, fontFamily: "'Instrument Serif', 'Georgia', serif", letterSpacing: -1 }}>
        Best<span style={{ color: COLORS.accent }}>Invest</span>
      </h1>
      <p style={{ color: COLORS.textMuted, fontSize: 16, maxWidth: 460, margin: "16px 0 40px", lineHeight: 1.6, fontFamily: "'IBM Plex Sans', sans-serif" }}>
        ניתוח מניות חכם לפי עקרונות Value Investing.<br />
        בדוק איכות העסק, חשב שווי פנימי, וגלה אם המחיר אטרקטיבי.
      </p>

      {/* Search */}
      <div style={{
        display: "flex", gap: 0, background: COLORS.surface,
        borderRadius: 14, border: `2px solid ${COLORS.cardBorder}`,
        overflow: "hidden", width: "100%", maxWidth: 480,
        transition: "border-color 0.2s",
      }}>
        <input
          value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
          placeholder="הזן סימול מניה — למשל AAPL"
          style={{
            flex: 1, padding: "16px 20px", border: "none", outline: "none",
            background: "transparent", color: COLORS.text, fontSize: 16,
            fontFamily: "'DM Mono', monospace", direction: "ltr", textAlign: "left",
          }}
        />
        <button onClick={() => ticker && onAnalyze(ticker)} style={{
          padding: "16px 32px", background: COLORS.accent, border: "none",
          color: COLORS.bg, fontWeight: 700, fontSize: 15, cursor: "pointer",
          fontFamily: "'IBM Plex Sans', sans-serif", letterSpacing: 0.5,
          transition: "opacity 0.2s",
        }}>
          Analyze ←
        </button>
      </div>

      {/* Quick picks */}
      <div style={{ display: "flex", gap: 8, marginTop: 20, flexWrap: "wrap", justifyContent: "center" }}>
        <span style={{ fontSize: 12, color: COLORS.textDim, alignSelf: "center", marginLeft: 4 }}>נסה:</span>
        {examples.map(t => (
          <button key={t} onClick={() => { setTicker(t); onAnalyze(t); }} style={{
            padding: "6px 14px", borderRadius: 8, border: `1px solid ${COLORS.cardBorder}`,
            background: COLORS.surface, color: COLORS.textMuted, fontSize: 13,
            cursor: "pointer", fontFamily: "'DM Mono', monospace",
            transition: "all 0.15s",
          }}
            onMouseEnter={e => { e.target.style.borderColor = COLORS.accent; e.target.style.color = COLORS.accent; }}
            onMouseLeave={e => { e.target.style.borderColor = COLORS.cardBorder; e.target.style.color = COLORS.textMuted; }}
          >{t}</button>
        ))}
      </div>

      {/* Disclaimer */}
      <div style={{
        marginTop: 48, padding: "12px 20px", background: COLORS.warnDim,
        borderRadius: 10, maxWidth: 520, border: `1px solid rgba(245,166,35,0.2)`,
      }}>
        <span style={{ fontSize: 12, color: COLORS.warn, fontWeight: 600 }}>⚠ הערה חשובה: </span>
        <span style={{ fontSize: 12, color: COLORS.textMuted }}>
          המערכת לצורכי לימוד ומחקר בלבד. אין לראות בתוצאות המלצה לקנייה או מכירה של ניירות ערך.
        </span>
      </div>
    </div>
  );
}

// ─── Screen: Overview ───
function OverviewScreen() {
  return (
    <div>
      {/* Company Header */}
      <div style={{
        display: "flex", justifyContent: "space-between", alignItems: "flex-start",
        flexWrap: "wrap", gap: 20, marginBottom: 32,
      }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
            <span style={{ fontSize: 32, fontWeight: 800, color: COLORS.text, fontFamily: "'Instrument Serif', serif" }}>Apple Inc.</span>
            <span style={{
              padding: "4px 12px", background: COLORS.accentDim, color: COLORS.accent,
              borderRadius: 6, fontSize: 14, fontWeight: 700, fontFamily: "'DM Mono', monospace",
            }}>AAPL</span>
          </div>
          <div style={{ display: "flex", gap: 16, fontSize: 13, color: COLORS.textMuted }}>
            <span>Technology</span>
            <span style={{ color: COLORS.textDim }}>•</span>
            <span>NASDAQ</span>
            <span style={{ color: COLORS.textDim }}>•</span>
            <span>USD</span>
          </div>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: 36, fontWeight: 700, color: COLORS.text, fontFamily: "'DM Mono', monospace" }}>$198.50</div>
          <div style={{ fontSize: 13, color: COLORS.accent }}>+1.23 (+0.62%) today</div>
        </div>
      </div>

      {/* Overall Verdict - The Hero Section */}
      <div style={{
        background: `linear-gradient(135deg, ${COLORS.card} 0%, ${COLORS.surface} 100%)`,
        border: `1px solid ${COLORS.cardBorder}`, borderRadius: 16,
        padding: 32, marginBottom: 28, position: "relative", overflow: "hidden",
      }}>
        <div style={{
          position: "absolute", top: -40, right: -40, width: 200, height: 200,
          borderRadius: "50%", background: COLORS.accentDim, filter: "blur(60px)",
        }} />
        <div style={{ position: "relative", zIndex: 1 }}>
          <div style={{ display: "flex", gap: 40, alignItems: "center", flexWrap: "wrap" }}>
            {/* Score Circle */}
            <div style={{ textAlign: "center" }}>
              <svg width="120" height="120" viewBox="0 0 120 120">
                <circle cx="60" cy="60" r="52" fill="none" stroke={COLORS.cardBorder} strokeWidth="6" />
                <circle cx="60" cy="60" r="52" fill="none" stroke={COLORS.accent} strokeWidth="6"
                  strokeDasharray={`${0.78 * 327} ${327}`} strokeDashoffset="0"
                  strokeLinecap="round" transform="rotate(-90 60 60)" />
                <text x="60" y="55" textAnchor="middle" fill={COLORS.text} fontSize="28" fontWeight="800"
                  fontFamily="'DM Mono', monospace">78</text>
                <text x="60" y="72" textAnchor="middle" fill={COLORS.textMuted} fontSize="11"
                  fontFamily="'IBM Plex Sans', sans-serif">מתוך 100</text>
              </svg>
            </div>

            <div style={{ flex: 1, minWidth: 260 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                <Badge status="pass" label="PASS — עסק איכותי במחיר הוגן" />
              </div>
              <p style={{ color: COLORS.textMuted, fontSize: 14, lineHeight: 1.7, margin: 0, direction: "rtl", fontFamily: "'IBM Plex Sans', sans-serif" }}>
                Apple מציגה צמיחה עקבית ב-4 מדדי Rule #1 לאורך 10 שנים,
                עם ROIC גבוה של 28% ומינוף סביר. המחיר הנוכחי נמצא
                מעט מעל מחיר ה-MOS, אך עדיין באזור הוגן ביחס לשווי הפנימי.
              </p>
            </div>
          </div>

          {/* Two-column split: Business vs Valuation */}
          <div style={{ display: "flex", gap: 16, marginTop: 24, flexWrap: "wrap" }}>
            <div style={{
              flex: 1, minWidth: 220, padding: "16px 20px",
              background: "rgba(0,212,170,0.06)", borderRadius: 10,
              border: "1px solid rgba(0,212,170,0.15)",
            }}>
              <div style={{ fontSize: 11, color: COLORS.accent, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 6, fontFamily: "'DM Mono', monospace" }}>
                איכות העסק
              </div>
              <div style={{ fontSize: 24, fontWeight: 700, color: COLORS.accent, fontFamily: "'DM Mono', monospace" }}>
                85 / 100
              </div>
              <div style={{ fontSize: 12, color: COLORS.textMuted, marginTop: 4 }}>עסק מצוין עם חפיר כלכלי חזק</div>
            </div>
            <div style={{
              flex: 1, minWidth: 220, padding: "16px 20px",
              background: "rgba(245,166,35,0.06)", borderRadius: 10,
              border: "1px solid rgba(245,166,35,0.15)",
            }}>
              <div style={{ fontSize: 11, color: COLORS.warn, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 6, fontFamily: "'DM Mono', monospace" }}>
                אטרקטיביות המחיר
              </div>
              <div style={{ fontSize: 24, fontWeight: 700, color: COLORS.warn, fontFamily: "'DM Mono', monospace" }}>
                62 / 100
              </div>
              <div style={{ fontSize: 12, color: COLORS.textMuted, marginTop: 4 }}>מחיר הוגן — לא זול אך לא מנופח</div>
            </div>
          </div>
        </div>
      </div>

      {/* Quick KPIs */}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        {[
          { label: "EPS Growth 10Y", value: "14.2%", ok: true },
          { label: "Revenue Growth 10Y", value: "8.1%", ok: false },
          { label: "ROIC", value: "28.3%", ok: true },
          { label: "Debt/FCF", value: "2.1 yrs", ok: true },
          { label: "Dilution", value: "-3.2%", ok: true },
        ].map((k, i) => (
          <div key={i} style={{
            flex: "1 1 140px", padding: "14px 16px",
            background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
            borderRadius: 10, textAlign: "center",
          }}>
            <div style={{ fontSize: 10, color: COLORS.textMuted, textTransform: "uppercase", letterSpacing: 1, marginBottom: 6, fontFamily: "'DM Mono', monospace" }}>{k.label}</div>
            <div style={{ fontSize: 20, fontWeight: 700, color: k.ok ? COLORS.accent : COLORS.warn, fontFamily: "'DM Mono', monospace" }}>{k.value}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Screen: Metrics (Rule #1 Dashboard) ───
function MetricsScreen() {
  return (
    <div>
      <div style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700, color: COLORS.text, margin: 0, fontFamily: "'Instrument Serif', serif" }}>
          Rule #1 Dashboard — <span style={{ color: COLORS.accent }}>AAPL</span>
        </h2>
        <p style={{ fontSize: 13, color: COLORS.textMuted, margin: "8px 0 0", direction: "rtl" }}>
          ארבעת מדדי הצמיחה המרכזיים + ROIC + יחס חוב + דילול מניות
        </p>
      </div>

      {/* Big 4 Cards */}
      <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 20 }}>
        <MetricCard title="EPS Growth" value="14.2%" sub="CAGR 10Y • Target ≥ 10%"
          status="pass" tooltip="Earnings Per Share — הרווח למניה. צמיחה עקבית מעל 10% מראה עסק שמגדיל רווחים בקצב בריא."
          sparkData={[0.3, 0.35, 0.4, 0.42, 0.5, 0.55, 0.6, 0.7, 0.75, 0.85]} />
        <MetricCard title="Revenue Growth" value="8.1%" sub="CAGR 10Y • Target ≥ 10%"
          status="watch" tooltip="צמיחת הכנסות. מתחת ל-10% זה לא רע, אך מצביע על עסק בוגר שגדל לאט יותר."
          sparkData={[0.4, 0.42, 0.45, 0.5, 0.52, 0.55, 0.58, 0.6, 0.63, 0.65]} />
        <MetricCard title="Equity Growth" value="11.8%" sub="CAGR 10Y • Target ≥ 10%"
          status="pass" tooltip="צמיחת ההון העצמי. הון שגדל מראה שהחברה מצמיחה ערך אמיתי לבעלי המניות."
          sparkData={[0.3, 0.32, 0.38, 0.4, 0.48, 0.55, 0.6, 0.68, 0.75, 0.8]} />
        <MetricCard title="FCF Growth" value="12.5%" sub="CAGR 10Y • Target ≥ 10%"
          status="pass" tooltip="תזרים מזומנים חופשי. הכסף שנשאר אחרי כל ההוצאות — הנתון הכי קשה לזייף." 
          sparkData={[0.35, 0.3, 0.45, 0.5, 0.48, 0.6, 0.65, 0.7, 0.78, 0.82]} />
      </div>

      {/* Secondary Metrics */}
      <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 28 }}>
        <MetricCard title="ROIC" value="28.3%" sub="Current • Target ≥ 15%"
          status="pass" tooltip="תשואה על ההון המושקע. מעל 15% לאורך שנים מעיד על חפיר כלכלי — יתרון תחרותי שקשה לחקות." />
        <MetricCard title="Debt / FCF" value="2.1 yrs" sub="Years to pay off • Target ≤ 3"
          status="pass" tooltip="כמה שנים ייקח לפרוע את כל החוב מתזרים חופשי. מתחת ל-3 שנים = מצב מצוין." />
        <MetricCard title="Share Dilution" value="-3.2%" sub="10Y change • Negative = Buyback"
          status="pass" tooltip="שינוי במספר המניות. ירידה (מספר שלילי) = החברה קונה בחזרה מניות = חיובי לבעלי המניות." />
      </div>

      {/* CAGR Breakdown Table */}
      <div style={{
        background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
        borderRadius: 12, overflow: "hidden",
      }}>
        <div style={{ padding: "16px 22px", borderBottom: `1px solid ${COLORS.cardBorder}` }}>
          <span style={{ fontSize: 14, fontWeight: 600, color: COLORS.text }}>פירוט צמיחה לפי תקופות</span>
        </div>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontFamily: "'DM Mono', monospace", fontSize: 13 }}>
            <thead>
              <tr style={{ color: COLORS.textMuted, textAlign: "left" }}>
                {["Metric", "1Y", "3Y", "5Y", "10Y", "Status"].map(h => (
                  <th key={h} style={{ padding: "12px 16px", fontWeight: 500, fontSize: 11, textTransform: "uppercase", letterSpacing: 1, borderBottom: `1px solid ${COLORS.cardBorder}` }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                { m: "EPS", y1: "18.5%", y3: "15.2%", y5: "14.8%", y10: "14.2%", s: "pass" },
                { m: "Revenue", y1: "5.2%", y3: "7.1%", y5: "8.0%", y10: "8.1%", s: "watch" },
                { m: "Equity", y1: "15.0%", y3: "12.5%", y5: "11.3%", y10: "11.8%", s: "pass" },
                { m: "FCF", y1: "10.2%", y3: "11.8%", y5: "12.0%", y10: "12.5%", s: "pass" },
              ].map((r, i) => (
                <tr key={i} style={{ borderBottom: `1px solid ${COLORS.cardBorder}` }}>
                  <td style={{ padding: "12px 16px", fontWeight: 600, color: COLORS.text }}>{r.m}</td>
                  {[r.y1, r.y3, r.y5, r.y10].map((v, j) => {
                    const num = parseFloat(v);
                    const c = num >= 10 ? COLORS.accent : num >= 7 ? COLORS.warn : COLORS.fail;
                    return <td key={j} style={{ padding: "12px 16px", color: c }}>{v}</td>;
                  })}
                  <td style={{ padding: "12px 16px" }}><Badge status={r.s} label={r.s === "pass" ? "Pass" : "Watch"} size="sm" /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 10-Year Raw Data Expandable */}
      <details style={{ marginTop: 16 }}>
        <summary style={{
          cursor: "pointer", padding: "14px 22px",
          background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
          borderRadius: 12, color: COLORS.textMuted, fontSize: 13,
          fontFamily: "'IBM Plex Sans', sans-serif",
        }}>
          📊 הצג טבלת נתונים היסטוריים מלאה (10 שנים)
        </summary>
        <div style={{
          marginTop: 8, padding: 20, background: COLORS.card,
          border: `1px solid ${COLORS.cardBorder}`, borderRadius: 12,
          fontSize: 12, color: COLORS.textMuted, fontFamily: "'DM Mono', monospace",
          overflowX: "auto",
        }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>{["Year", "EPS", "Revenue(B)", "Equity(B)", "FCF(B)", "ROIC", "Shares(B)"].map(h => (
                <th key={h} style={{ padding: "8px 12px", textAlign: "left", fontSize: 10, color: COLORS.textDim, borderBottom: `1px solid ${COLORS.cardBorder}` }}>{h}</th>
              ))}</tr>
            </thead>
            <tbody>
              {[2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015].map((yr, i) => (
                <tr key={yr} style={{ borderBottom: `1px solid ${COLORS.cardBorder}`, opacity: 0.7 + i * 0.03 }}>
                  <td style={{ padding: "8px 12px", color: COLORS.text }}>{yr}</td>
                  <td style={{ padding: "8px 12px" }}>${(6.5 - i * 0.4).toFixed(2)}</td>
                  <td style={{ padding: "8px 12px" }}>${(385 - i * 20).toFixed(0)}</td>
                  <td style={{ padding: "8px 12px" }}>${(74 - i * 4).toFixed(0)}</td>
                  <td style={{ padding: "8px 12px" }}>${(110 - i * 8).toFixed(0)}</td>
                  <td style={{ padding: "8px 12px" }}>{(28 + i * 0.5).toFixed(1)}%</td>
                  <td style={{ padding: "8px 12px" }}>{(15.4 + i * 0.3).toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}

// ─── Screen: Valuation ───
function ValuationScreen() {
  const stickerPrice = 245;
  const mosPrice = 122.5;
  const currentPrice = 198.5;
  const barMax = 300;
  const bar = (val) => `${(val / barMax) * 100}%`;

  return (
    <div>
      <h2 style={{ fontSize: 22, fontWeight: 700, color: COLORS.text, margin: "0 0 8px", fontFamily: "'Instrument Serif', serif" }}>
        הערכת שווי — <span style={{ color: COLORS.accent }}>AAPL</span>
      </h2>
      <p style={{ fontSize: 13, color: COLORS.textMuted, margin: "0 0 28px", direction: "rtl" }}>
        חישוב Sticker Price לפי Rule #1 עם Margin of Safety של 50%
      </p>

      {/* Price Comparison Visual */}
      <div style={{
        background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
        borderRadius: 16, padding: 32, marginBottom: 24,
      }}>
        <div style={{ marginBottom: 28 }}>
          {/* Sticker Price Bar */}
          <div style={{ marginBottom: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <Tip text="השווי הפנימי המוערך של המניה — המחיר ההוגן שהיית מוכן לשלם אם היית קונה את כל העסק.">
                <span style={{ fontSize: 13, color: COLORS.textMuted }}>Sticker Price</span>
              </Tip>
              <span style={{ fontSize: 16, fontWeight: 700, color: COLORS.accent, fontFamily: "'DM Mono', monospace" }}>${stickerPrice}</span>
            </div>
            <div style={{ height: 10, background: COLORS.surface, borderRadius: 6, overflow: "hidden", position: "relative" }}>
              <div style={{ width: bar(stickerPrice), height: "100%", background: `linear-gradient(90deg, ${COLORS.accent}88, ${COLORS.accent})`, borderRadius: 6 }} />
            </div>
          </div>

          {/* Current Price Bar */}
          <div style={{ marginBottom: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <span style={{ fontSize: 13, color: COLORS.textMuted }}>מחיר נוכחי</span>
              <span style={{ fontSize: 16, fontWeight: 700, color: COLORS.warn, fontFamily: "'DM Mono', monospace" }}>${currentPrice}</span>
            </div>
            <div style={{ height: 10, background: COLORS.surface, borderRadius: 6, overflow: "hidden" }}>
              <div style={{ width: bar(currentPrice), height: "100%", background: `linear-gradient(90deg, ${COLORS.warn}88, ${COLORS.warn})`, borderRadius: 6 }} />
            </div>
          </div>

          {/* MOS Price Bar */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <Tip text="מחיר הקנייה האידיאלי — 50% מ-Sticker Price. קנייה במחיר הזה נותנת לך מרווח ביטחון גדול למקרה שהתחזית אופטימית מדי.">
                <span style={{ fontSize: 13, color: COLORS.textMuted }}>Margin of Safety Price</span>
              </Tip>
              <span style={{ fontSize: 16, fontWeight: 700, color: COLORS.fail, fontFamily: "'DM Mono', monospace" }}>${mosPrice}</span>
            </div>
            <div style={{ height: 10, background: COLORS.surface, borderRadius: 6, overflow: "hidden" }}>
              <div style={{ width: bar(mosPrice), height: "100%", background: `linear-gradient(90deg, ${COLORS.fail}88, ${COLORS.fail})`, borderRadius: 6 }} />
            </div>
          </div>
        </div>

        {/* Verdict Box */}
        <div style={{
          padding: "18px 22px", background: COLORS.warnDim, borderRadius: 12,
          border: `1px solid rgba(245,166,35,0.2)`, direction: "rtl",
        }}>
          <div style={{ fontSize: 14, fontWeight: 600, color: COLORS.warn, marginBottom: 4 }}>
            💰 תמחור הוגן — לא זול אך לא מנופח
          </div>
          <div style={{ fontSize: 13, color: COLORS.textMuted, lineHeight: 1.7 }}>
            המחיר הנוכחי ($198.50) נמצא מתחת ל-Sticker Price ($245) אך מעל ל-MOS ($122.50).
            זה אומר שהעסק נסחר במחיר סביר, אבל לא במחיר מציאה. משקיע זהיר יחכה לירידה, משקיע שמכיר את העסק לעומק עשוי לשקול רכישה הדרגתית.
          </div>
        </div>
      </div>

      {/* Calculation Parameters */}
      <div style={{
        background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
        borderRadius: 12, padding: 24,
      }}>
        <div style={{ fontSize: 14, fontWeight: 600, color: COLORS.text, marginBottom: 16 }}>פרמטרי החישוב</div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 16 }}>
          {[
            { label: "Current EPS", value: "$6.50" },
            { label: "Conservative Growth (g)", value: "12.0%" },
            { label: "Future P/E", value: "20.0x" },
            { label: "Required Return (MARR)", value: "15.0%" },
            { label: "Future EPS (10Y)", value: "$20.19" },
            { label: "Future Price", value: "$403.80" },
          ].map((p, i) => (
            <div key={i} style={{ padding: "12px 16px", background: COLORS.surface, borderRadius: 8 }}>
              <div style={{ fontSize: 10, color: COLORS.textMuted, textTransform: "uppercase", letterSpacing: 1, marginBottom: 4, fontFamily: "'DM Mono', monospace" }}>{p.label}</div>
              <div style={{ fontSize: 18, fontWeight: 600, color: COLORS.text, fontFamily: "'DM Mono', monospace" }}>{p.value}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Screen: Screener ───
function ScreenerScreen() {
  const [progress, setProgress] = useState(14);
  const total = 20;
  const results = [
    { t: "AAPL", name: "Apple", bq: 85, val: 62, overall: "pass", price: "$198", mos: "$122", gap: "-38%" },
    { t: "MSFT", name: "Microsoft", bq: 90, val: 45, overall: "watch", price: "$420", mos: "$180", gap: "-57%" },
    { t: "JNJ", name: "Johnson & Johnson", bq: 72, val: 78, overall: "pass", price: "$155", mos: "$148", gap: "-5%" },
    { t: "KO", name: "Coca-Cola", bq: 68, val: 55, overall: "watch", price: "$62", mos: "$35", gap: "-44%" },
    { t: "GOOGL", name: "Alphabet", bq: 82, val: 72, overall: "pass", price: "$175", mos: "$145", gap: "-17%" },
    { t: "META", name: "Meta", bq: 75, val: 68, overall: "pass", price: "$505", mos: "$380", gap: "-25%" },
    { t: "INTC", name: "Intel", bq: 28, val: 30, overall: "fail", price: "$31", mos: "N/A", gap: "N/A" },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: 24, flexWrap: "wrap", gap: 16 }}>
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, color: COLORS.text, margin: 0, fontFamily: "'Instrument Serif', serif" }}>Screener</h2>
          <p style={{ fontSize: 13, color: COLORS.textMuted, margin: "6px 0 0" }}>סריקת רשימת מניות וסינון לפי קריטריוני Rule #1</p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button style={{
            padding: "10px 20px", background: COLORS.surface, border: `1px solid ${COLORS.cardBorder}`,
            borderRadius: 10, color: COLORS.textMuted, fontSize: 13, cursor: "pointer",
          }}>📁 Import CSV</button>
          <button style={{
            padding: "10px 20px", background: COLORS.accent, border: "none",
            borderRadius: 10, color: COLORS.bg, fontSize: 13, fontWeight: 600, cursor: "pointer",
          }}>▶ Start Scan</button>
        </div>
      </div>

      {/* Progress */}
      <div style={{
        background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
        borderRadius: 12, padding: "16px 22px", marginBottom: 20,
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
          <span style={{ fontSize: 13, color: COLORS.text }}>מנתח מניה {progress} מתוך {total}...</span>
          <span style={{ fontSize: 13, color: COLORS.accent, fontFamily: "'DM Mono', monospace" }}>{Math.round(progress / total * 100)}%</span>
        </div>
        <div style={{ height: 6, background: COLORS.surface, borderRadius: 4, overflow: "hidden" }}>
          <div style={{
            width: `${(progress / total) * 100}%`, height: "100%",
            background: `linear-gradient(90deg, ${COLORS.accent}, ${COLORS.gold})`,
            borderRadius: 4, transition: "width 0.5s ease",
          }} />
        </div>
      </div>

      {/* Results Table */}
      <div style={{
        background: COLORS.card, border: `1px solid ${COLORS.cardBorder}`,
        borderRadius: 12, overflow: "hidden",
      }}>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13, fontFamily: "'IBM Plex Sans', sans-serif" }}>
            <thead>
              <tr style={{ background: COLORS.surface }}>
                {["Ticker", "Company", "Business Quality", "Valuation", "Price", "MOS Price", "Gap", "Status"].map(h => (
                  <th key={h} style={{
                    padding: "12px 16px", textAlign: "left", fontSize: 10,
                    color: COLORS.textMuted, fontWeight: 600, textTransform: "uppercase",
                    letterSpacing: 1, fontFamily: "'DM Mono', monospace",
                    borderBottom: `1px solid ${COLORS.cardBorder}`,
                  }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {results.map((r, i) => (
                <tr key={i} style={{
                  borderBottom: `1px solid ${COLORS.cardBorder}`,
                  cursor: "pointer", transition: "background 0.15s",
                }}
                  onMouseEnter={e => e.currentTarget.style.background = COLORS.surfaceHover}
                  onMouseLeave={e => e.currentTarget.style.background = "transparent"}
                >
                  <td style={{ padding: "14px 16px", fontWeight: 700, color: COLORS.accent, fontFamily: "'DM Mono', monospace" }}>{r.t}</td>
                  <td style={{ padding: "14px 16px", color: COLORS.text }}>{r.name}</td>
                  <td style={{ padding: "14px 16px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <div style={{ width: 60, height: 5, background: COLORS.surface, borderRadius: 3 }}>
                        <div style={{ width: `${r.bq}%`, height: "100%", background: r.bq >= 70 ? COLORS.accent : r.bq >= 50 ? COLORS.warn : COLORS.fail, borderRadius: 3 }} />
                      </div>
                      <span style={{ color: COLORS.textMuted, fontFamily: "'DM Mono', monospace", fontSize: 12 }}>{r.bq}</span>
                    </div>
                  </td>
                  <td style={{ padding: "14px 16px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <div style={{ width: 60, height: 5, background: COLORS.surface, borderRadius: 3 }}>
                        <div style={{ width: `${r.val}%`, height: "100%", background: r.val >= 70 ? COLORS.accent : r.val >= 50 ? COLORS.warn : COLORS.fail, borderRadius: 3 }} />
                      </div>
                      <span style={{ color: COLORS.textMuted, fontFamily: "'DM Mono', monospace", fontSize: 12 }}>{r.val}</span>
                    </div>
                  </td>
                  <td style={{ padding: "14px 16px", fontFamily: "'DM Mono', monospace", color: COLORS.text }}>{r.price}</td>
                  <td style={{ padding: "14px 16px", fontFamily: "'DM Mono', monospace", color: r.mos === "N/A" ? COLORS.gray : COLORS.text }}>{r.mos}</td>
                  <td style={{ padding: "14px 16px", fontFamily: "'DM Mono', monospace", color: r.gap === "N/A" ? COLORS.gray : parseFloat(r.gap) > -20 ? COLORS.accent : COLORS.warn }}>{r.gap}</td>
                  <td style={{ padding: "14px 16px" }}><Badge status={r.overall} label={r.overall === "pass" ? "Pass" : r.overall === "watch" ? "Watch" : "Fail"} size="sm" /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Export */}
      <div style={{ marginTop: 16, display: "flex", justifyContent: "flex-end" }}>
        <button style={{
          padding: "10px 20px", background: COLORS.surface, border: `1px solid ${COLORS.cardBorder}`,
          borderRadius: 10, color: COLORS.textMuted, fontSize: 13, cursor: "pointer",
          fontFamily: "'IBM Plex Sans', sans-serif",
        }}>
          📥 Export to CSV
        </button>
      </div>
    </div>
  );
}

// ─── Main App Shell ───
export default function BestInvestMockup() {
  const [activeScreen, setActiveScreen] = useState("Home");
  const [activeTicker, setActiveTicker] = useState(null);

  const handleAnalyze = (ticker) => {
    setActiveTicker(ticker);
    setActiveScreen("Overview");
  };

  return (
    <div style={{
      minHeight: "100vh", background: COLORS.bg, color: COLORS.text,
      fontFamily: "'IBM Plex Sans', -apple-system, sans-serif",
    }}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&family=Instrument+Serif&display=swap" rel="stylesheet" />

      {/* Top Nav */}
      <nav style={{
        display: "flex", justifyContent: "space-between", alignItems: "center",
        padding: "12px 28px", borderBottom: `1px solid ${COLORS.cardBorder}`,
        background: `${COLORS.bg}ee`, backdropFilter: "blur(12px)",
        position: "sticky", top: 0, zIndex: 50,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
          <span
            onClick={() => { setActiveScreen("Home"); setActiveTicker(null); }}
            style={{ fontSize: 20, fontWeight: 800, cursor: "pointer", fontFamily: "'Instrument Serif', serif" }}
          >
            Best<span style={{ color: COLORS.accent }}>Invest</span>
          </span>

          {activeTicker && (
            <div style={{ display: "flex", gap: 2 }}>
              {screens.map(s => (
                <button key={s} onClick={() => setActiveScreen(s)} style={{
                  padding: "6px 14px", borderRadius: 8, border: "none",
                  background: activeScreen === s ? COLORS.accentDim : "transparent",
                  color: activeScreen === s ? COLORS.accent : COLORS.textMuted,
                  fontSize: 13, cursor: "pointer", fontWeight: activeScreen === s ? 600 : 400,
                  transition: "all 0.15s",
                }}>{s}</button>
              ))}
            </div>
          )}
        </div>

        {activeTicker && (
          <div style={{
            padding: "6px 14px", background: COLORS.surface, borderRadius: 8,
            fontSize: 13, color: COLORS.accent, fontFamily: "'DM Mono', monospace",
            border: `1px solid ${COLORS.cardBorder}`,
          }}>
            {activeTicker}
          </div>
        )}
      </nav>

      {/* Content */}
      <main style={{ maxWidth: 1100, margin: "0 auto", padding: "32px 24px" }}>
        {activeScreen === "Home" && <HomeScreen onAnalyze={handleAnalyze} />}
        {activeScreen === "Overview" && <OverviewScreen />}
        {activeScreen === "Metrics" && <MetricsScreen />}
        {activeScreen === "Valuation" && <ValuationScreen />}
        {activeScreen === "Screener" && <ScreenerScreen />}
      </main>

      {/* Footer */}
      <footer style={{
        padding: "20px 28px", borderTop: `1px solid ${COLORS.cardBorder}`,
        textAlign: "center", fontSize: 11, color: COLORS.textDim,
      }}>
        BestInvest MVP • Rule #1 & Benjamin Graham Analysis • לצורכי לימוד ומחקר בלבד — אין לראות בתוצאות המלצת השקעה
      </footer>
    </div>
  );
}
