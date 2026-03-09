import { useState, useEffect } from "react";
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, AreaChart, Area } from "recharts";

// ── Sample data ──────────────────────────────────────────────────────────────

const DIAGNOSES = [
  { name: "Hypertension", count: 42 },
  { name: "Type 2 Diabetes", count: 38 },
  { name: "Pneumonia", count: 29 },
  { name: "AMI", count: 24 },
  { name: "COPD", count: 21 },
  { name: "Stroke", count: 18 },
  { name: "Appendicitis", count: 15 },
  { name: "Depression", count: 13 },
];

const DEPARTMENTS = [
  { name: "Cardiology", value: 45, color: "#e05c5c" },
  { name: "Oncology", value: 32, color: "#e08c5c" },
  { name: "Neurology", value: 28, color: "#d4b84a" },
  { name: "Orthopedics", value: 24, color: "#5ca85c" },
  { name: "Pediatrics", value: 22, color: "#5c8ce0" },
  { name: "Emergency", value: 19, color: "#a05ce0" },
  { name: "ICU", value: 14, color: "#5ccdcd" },
];

const AGE_BANDS = [
  { band: "0-17", count: 18 },
  { band: "18-29", count: 27 },
  { band: "30-44", count: 41 },
  { band: "45-59", count: 55 },
  { band: "60-74", count: 48 },
  { band: "75+",   count: 33 },
];

const HOURLY = [
  { h: "00", events: 3 },  { h: "01", events: 1 },  { h: "02", events: 2 },
  { h: "03", events: 0 },  { h: "04", events: 1 },  { h: "05", events: 0 },
  { h: "06", events: 4 },  { h: "07", events: 18 }, { h: "08", events: 42 },
  { h: "09", events: 67 }, { h: "10", events: 88 }, { h: "11", events: 94 },
  { h: "12", events: 72 }, { h: "13", events: 85 }, { h: "14", events: 91 },
  { h: "15", events: 78 }, { h: "16", events: 69 }, { h: "17", events: 53 },
  { h: "18", events: 31 }, { h: "19", events: 12 }, { h: "20", events: 8 },
  { h: "21", events: 5 },  { h: "22", events: 3 },  { h: "23", events: 2 },
];

const ANOMALY_TIMELINE = [
  { day: "Feb 22", alerts: 1 }, { day: "Feb 23", alerts: 0 },
  { day: "Feb 24", alerts: 2 }, { day: "Feb 25", alerts: 1 },
  { day: "Feb 26", alerts: 0 }, { day: "Feb 27", alerts: 3 },
  { day: "Feb 28", alerts: 1 }, { day: "Mar 01", alerts: 0 },
  { day: "Mar 02", alerts: 4 }, { day: "Mar 03", alerts: 2 },
  { day: "Mar 04", alerts: 1 }, { day: "Mar 05", alerts: 7 },
  { day: "Mar 06", alerts: 3 }, { day: "Mar 07", alerts: 5 },
];

const STAFF_RISK = [
  { username: "nurse_2",   role: "Nurse",  dept: "Oncology",   score: 0.891, flagged: true },
  { username: "clerk_1",   role: "Clerk",  dept: "Admin",      score: 0.654, flagged: true },
  { username: "dr_jones",  role: "Doctor", dept: "Oncology",   score: 0.312, flagged: false },
  { username: "nurse_1",   role: "Nurse",  dept: "Cardiology", score: 0.188, flagged: false },
  { username: "dr_smith",  role: "Doctor", dept: "Cardiology", score: 0.091, flagged: false },
];

const ALERTS = [
  { id: 1, user: "nurse_2",  type: "bulk_access",   severity: "high",     desc: "Accessed 82 unique patients in 1 hour", time: "2 hrs ago",   resolved: false },
  { id: 2, user: "clerk_1",  type: "off_hours",     severity: "medium",   desc: "47 actions between 02:00–03:30 AM",      time: "5 hrs ago",   resolved: false },
  { id: 3, user: "nurse_2",  type: "denied_probe",  severity: "critical", desc: "9 denied access attempts to admin panel", time: "2 hrs ago",  resolved: false },
  { id: 4, user: "dr_jones", type: "ml_anomaly",    severity: "medium",   desc: "ML score 0.71 — unusual search pattern", time: "Yesterday",   resolved: true },
  { id: 5, user: "clerk_1",  type: "rapid_fire",    severity: "medium",   desc: "Requests 0.8s apart — possible script",   time: "6 hrs ago",   resolved: false },
];

const AUDIT_SAMPLE = [
  { time: "14:32:01", user: "nurse_2",   action: "VIEW",   resource: "patient",    status: "success", anomalous: true },
  { time: "14:32:03", user: "nurse_2",   action: "VIEW",   resource: "patient",    status: "success", anomalous: true },
  { time: "14:31:55", user: "dr_smith",  action: "UPDATE", resource: "patient",    status: "success", anomalous: false },
  { time: "14:30:12", user: "clerk_1",   action: "SEARCH", resource: "patient",    status: "success", anomalous: false },
  { time: "14:28:44", user: "nurse_1",   action: "VIEW",   resource: "patient",    status: "success", anomalous: false },
  { time: "03:12:18", user: "clerk_1",   action: "VIEW",   resource: "analytics",  status: "denied",  anomalous: true },
  { time: "14:25:01", user: "dr_jones",  action: "EXPORT", resource: "patient",    status: "denied",  anomalous: false },
];

// ── Sub-components ────────────────────────────────────────────────────────────

const KpiCard = ({ label, value, sub, color, icon }) => (
  <div style={{
    background: "rgba(255,255,255,0.04)",
    border: `1px solid ${color}40`,
    borderLeft: `3px solid ${color}`,
    borderRadius: 10,
    padding: "18px 20px",
    position: "relative",
    overflow: "hidden",
  }}>
    <div style={{ fontSize: 28, marginBottom: 4 }}>{icon}</div>
    <div style={{ fontSize: 32, fontWeight: 700, color, fontFamily: "'DM Mono', monospace" }}>{value}</div>
    <div style={{ fontSize: 13, color: "#9ca3af", marginTop: 2 }}>{label}</div>
    {sub && <div style={{ fontSize: 11, color: color, marginTop: 4, opacity: 0.8 }}>{sub}</div>}
  </div>
);

const SectionHeader = ({ title, icon }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
    <span style={{ fontSize: 16 }}>{icon}</span>
    <span style={{ fontSize: 14, fontWeight: 600, color: "#e2e8f0", textTransform: "uppercase", letterSpacing: "0.08em" }}>{title}</span>
    <div style={{ flex: 1, height: 1, background: "rgba(255,255,255,0.07)", marginLeft: 8 }} />
  </div>
);

const Badge = ({ label, color }) => (
  <span style={{
    background: `${color}22`, color, border: `1px solid ${color}55`,
    borderRadius: 4, padding: "2px 8px", fontSize: 11, fontWeight: 600, whiteSpace: "nowrap",
  }}>{label}</span>
);

const severityColor = (s) => ({ critical: "#ef4444", high: "#f97316", medium: "#eab308", low: "#22c55e", none: "#6b7280" }[s] || "#6b7280");
const actionColor   = (a) => ({ VIEW: "#60a5fa", SEARCH: "#a78bfa", EXPORT: "#f97316", UPDATE: "#34d399", DELETE: "#ef4444", LOGIN: "#6b7280", LOGOUT: "#6b7280" }[a] || "#9ca3af");

// ── Main Dashboard ────────────────────────────────────────────────────────────

export default function Dashboard() {
  const [tab, setTab]             = useState("overview");
  const [alerts, setAlerts]       = useState(ALERTS);
  const [scanning, setScanning]   = useState(false);
  const [scanResult, setScanResult] = useState(null);

  const unresolvedAlerts = alerts.filter(a => !a.resolved).length;

  const handleResolve = (id) => setAlerts(a => a.map(al => al.id === id ? { ...al, resolved: true } : al));

  const handleScan = () => {
    setScanning(true);
    setScanResult(null);
    setTimeout(() => {
      setScanning(false);
      setScanResult({ scanned: 5, flagged: 2, newAlerts: 1 });
    }, 2200);
  };

  const TABS = [
    { id: "overview",  label: "Patient Overview",   icon: "🏥" },
    { id: "security",  label: "Security Monitor",   icon: "🛡️" },
    { id: "threats",   label: "Insider Threats",    icon: "⚠️" },
    { id: "audit",     label: "Audit Trail",        icon: "📋" },
  ];

  const bg = "#0f1117";
  const card = "rgba(255,255,255,0.03)";

  return (
    <div style={{ fontFamily: "'Inter', system-ui, sans-serif", background: bg, minHeight: "100vh", color: "#e2e8f0", fontSize: 14 }}>
      
      {/* Header */}
      <div style={{ background: "rgba(255,255,255,0.03)", borderBottom: "1px solid rgba(255,255,255,0.08)", padding: "14px 28px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ width: 36, height: 36, borderRadius: 8, background: "linear-gradient(135deg, #3b82f6, #8b5cf6)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 18 }}>🏥</div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 15 }}>HealthGuard Analytics</div>
            <div style={{ fontSize: 11, color: "#6b7280" }}>Privacy-Preserving Healthcare Intelligence Platform</div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
          <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
            <div style={{ width: 8, height: 8, borderRadius: "50%", background: "#22c55e", boxShadow: "0 0 8px #22c55e" }} />
            <span style={{ fontSize: 12, color: "#9ca3af" }}>System Online</span>
          </div>
          {unresolvedAlerts > 0 && (
            <div style={{ background: "#ef444422", border: "1px solid #ef444455", color: "#ef4444", borderRadius: 20, padding: "3px 12px", fontSize: 12, fontWeight: 600 }}>
              ⚠️ {unresolvedAlerts} Active Alerts
            </div>
          )}
          <div style={{ fontSize: 12, color: "#6b7280" }}>Logged in as: <span style={{ color: "#93c5fd" }}>admin1</span></div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: "flex", gap: 4, padding: "12px 28px 0", borderBottom: "1px solid rgba(255,255,255,0.07)" }}>
        {TABS.map(t => (
          <button key={t.id} onClick={() => setTab(t.id)} style={{
            background: tab === t.id ? "rgba(59,130,246,0.15)" : "transparent",
            border: tab === t.id ? "1px solid rgba(59,130,246,0.4)" : "1px solid transparent",
            borderBottom: "none", color: tab === t.id ? "#93c5fd" : "#9ca3af",
            borderRadius: "8px 8px 0 0", padding: "8px 18px", cursor: "pointer",
            fontSize: 13, fontWeight: tab === t.id ? 600 : 400,
            display: "flex", alignItems: "center", gap: 6,
          }}>
            <span>{t.icon}</span> {t.label}
            {t.id === "threats" && unresolvedAlerts > 0 && (
              <span style={{ background: "#ef4444", color: "white", borderRadius: 10, padding: "1px 6px", fontSize: 10, fontWeight: 700 }}>{unresolvedAlerts}</span>
            )}
          </button>
        ))}
      </div>

      {/* Content */}
      <div style={{ padding: 28 }}>

        {/* ── OVERVIEW TAB ── */}
        {tab === "overview" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
              <KpiCard label="Total Patients" value="222" sub="↑ 12 this week" color="#3b82f6" icon="👥" />
              <KpiCard label="Currently Admitted" value="89"  sub="40% occupancy" color="#8b5cf6" icon="🛏️" />
              <KpiCard label="Departments Active" value="7"   sub="All operational" color="#22c55e" icon="🏢" />
              <KpiCard label="Avg Stay (days)" value="6.3"  sub="↓ 0.4 vs last month" color="#f59e0b" icon="📅" />
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1.5fr 1fr", gap: 20 }}>
              <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
                <SectionHeader title="Top Diagnoses" icon="🩺" />
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={DIAGNOSES} layout="vertical" margin={{ left: 10, right: 20 }}>
                    <XAxis type="number" tick={{ fill: "#6b7280", fontSize: 11 }} />
                    <YAxis type="category" dataKey="name" tick={{ fill: "#9ca3af", fontSize: 11 }} width={120} />
                    <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#e2e8f0" }} />
                    <Bar dataKey="count" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
                <SectionHeader title="Patients by Department" icon="🏢" />
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie data={DEPARTMENTS} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} innerRadius={50} paddingAngle={3}>
                      {DEPARTMENTS.map((d, i) => <Cell key={i} fill={d.color} />)}
                    </Pie>
                    <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#e2e8f0" }} />
                  </PieChart>
                </ResponsiveContainer>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 4 }}>
                  {DEPARTMENTS.map(d => (
                    <div key={d.name} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 11, color: "#9ca3af" }}>
                      <div style={{ width: 8, height: 8, borderRadius: 2, background: d.color }} />
                      {d.name}
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
              <SectionHeader title="Patient Age Distribution (Anonymized — Age Bands)" icon="📊" />
              <ResponsiveContainer width="100%" height={160}>
                <BarChart data={AGE_BANDS}>
                  <XAxis dataKey="band" tick={{ fill: "#9ca3af", fontSize: 12 }} />
                  <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#e2e8f0" }} />
                  <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
              <div style={{ marginTop: 8, fontSize: 11, color: "#6b7280" }}>⚙️ Note: Exact dates of birth are never exposed — age bands apply differential privacy noise (ε=1.5)</div>
            </div>
          </div>
        )}

        {/* ── SECURITY MONITOR TAB ── */}
        {tab === "security" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
              <KpiCard label="Active Alerts"      value={unresolvedAlerts} sub="Unresolved"       color="#ef4444" icon="🚨" />
              <KpiCard label="Critical Alerts"    value="1"  sub="Requires action"   color="#f97316" icon="🔴" />
              <KpiCard label="Flagged Staff"       value="2"  sub="Under review"      color="#eab308" icon="🚩" />
              <KpiCard label="Denied Attempts 24h" value="23" sub="↑ 8 vs yesterday" color="#a78bfa" icon="🔒" />
            </div>

            <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
              <SectionHeader title="Data Access Events — Hourly Distribution (Last 7 Days)" icon="⏰" />
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={HOURLY}>
                  <defs>
                    <linearGradient id="hourGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="h" tick={{ fill: "#9ca3af", fontSize: 11 }} />
                  <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#e2e8f0" }} formatter={(v) => [`${v} events`, "Access events"]} />
                  <Area type="monotone" dataKey="events" stroke="#3b82f6" fill="url(#hourGrad)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
              <div style={{ display: "flex", gap: 16, marginTop: 8 }}>
                <div style={{ fontSize: 11, color: "#22c55e" }}>✅ Business hours (07:00–20:00): Normal</div>
                <div style={{ fontSize: 11, color: "#ef4444" }}>🚨 Off-hours spikes detected for staff_id=5</div>
              </div>
            </div>

            <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
              <SectionHeader title="Anomaly Alerts Timeline (14 Days)" icon="📈" />
              <ResponsiveContainer width="100%" height={180}>
                <AreaChart data={ANOMALY_TIMELINE}>
                  <defs>
                    <linearGradient id="alertGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#ef4444" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="day" tick={{ fill: "#9ca3af", fontSize: 10 }} />
                  <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} allowDecimals={false} />
                  <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#e2e8f0" }} />
                  <Area type="monotone" dataKey="alerts" stroke="#ef4444" fill="url(#alertGrad)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* ── INSIDER THREATS TAB ── */}
        {tab === "threats" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div style={{ fontSize: 13, color: "#9ca3af" }}>AI-powered anomaly detection — Isolation Forest model running every 15 minutes</div>
              <button onClick={handleScan} disabled={scanning} style={{
                background: scanning ? "rgba(59,130,246,0.1)" : "rgba(59,130,246,0.2)",
                border: "1px solid rgba(59,130,246,0.5)", color: "#93c5fd",
                borderRadius: 8, padding: "8px 18px", cursor: scanning ? "not-allowed" : "pointer",
                fontSize: 13, fontWeight: 600, display: "flex", alignItems: "center", gap: 8,
              }}>
                {scanning ? "⟳ Scanning..." : "▶ Run ML Scan Now"}
              </button>
            </div>

            {scanResult && (
              <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid rgba(34,197,94,0.3)", borderRadius: 10, padding: "12px 16px", display: "flex", gap: 24 }}>
                <span style={{ color: "#22c55e", fontWeight: 600 }}>✓ Scan Complete</span>
                <span style={{ color: "#9ca3af" }}>Scanned: <b style={{ color: "#e2e8f0" }}>{scanResult.scanned}</b> staff</span>
                <span style={{ color: "#9ca3af" }}>Flagged: <b style={{ color: "#f97316" }}>{scanResult.flagged}</b></span>
                <span style={{ color: "#9ca3af" }}>New Alerts: <b style={{ color: "#ef4444" }}>{scanResult.newAlerts}</b></span>
              </div>
            )}

            {/* Risk scores table */}
            <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
              <SectionHeader title="Staff Risk Scores (AI Model)" icon="🤖" />
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.08)" }}>
                    {["Username","Role","Department","Risk Score","Status"].map(h => (
                      <th key={h} style={{ textAlign: "left", padding: "8px 12px", fontSize: 11, color: "#6b7280", textTransform: "uppercase", letterSpacing: "0.06em" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {STAFF_RISK.map((s, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid rgba(255,255,255,0.04)", background: s.flagged ? "rgba(239,68,68,0.04)" : "transparent" }}>
                      <td style={{ padding: "10px 12px", fontFamily: "'DM Mono', monospace", color: s.flagged ? "#fca5a5" : "#e2e8f0" }}>{s.username}</td>
                      <td style={{ padding: "10px 12px" }}><Badge label={s.role} color={s.role === "Doctor" ? "#3b82f6" : s.role === "Nurse" ? "#8b5cf6" : "#6b7280"} /></td>
                      <td style={{ padding: "10px 12px", color: "#9ca3af" }}>{s.dept}</td>
                      <td style={{ padding: "10px 12px" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                          <div style={{ flex: 1, height: 6, background: "rgba(255,255,255,0.08)", borderRadius: 3, maxWidth: 120 }}>
                            <div style={{ height: "100%", borderRadius: 3, width: `${s.score * 100}%`, background: s.score > 0.7 ? "#ef4444" : s.score > 0.4 ? "#f97316" : "#22c55e" }} />
                          </div>
                          <span style={{ fontFamily: "'DM Mono', monospace", color: s.score > 0.7 ? "#ef4444" : s.score > 0.4 ? "#f97316" : "#22c55e", fontSize: 13 }}>{s.score.toFixed(3)}</span>
                        </div>
                      </td>
                      <td style={{ padding: "10px 12px" }}>
                        {s.flagged ? <Badge label="⚠ FLAGGED" color="#ef4444" /> : <Badge label="✓ Clear" color="#22c55e" />}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Alerts list */}
            <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, padding: 20 }}>
              <SectionHeader title="Active Anomaly Alerts" icon="🚨" />
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {alerts.map(a => (
                  <div key={a.id} style={{
                    background: a.resolved ? "rgba(255,255,255,0.02)" : `${severityColor(a.severity)}08`,
                    border: `1px solid ${a.resolved ? "rgba(255,255,255,0.06)" : severityColor(a.severity) + "33"}`,
                    borderLeft: `3px solid ${a.resolved ? "#374151" : severityColor(a.severity)}`,
                    borderRadius: 8, padding: "12px 16px",
                    display: "flex", alignItems: "center", gap: 12, opacity: a.resolved ? 0.5 : 1,
                  }}>
                    <Badge label={a.severity.toUpperCase()} color={severityColor(a.severity)} />
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, color: "#e2e8f0" }}>
                        <span style={{ color: "#93c5fd", fontFamily: "'DM Mono', monospace" }}>{a.user}</span>
                        {" — "}{a.type.replace("_", " ")}
                      </div>
                      <div style={{ fontSize: 12, color: "#9ca3af", marginTop: 2 }}>{a.desc}</div>
                    </div>
                    <div style={{ fontSize: 11, color: "#6b7280", whiteSpace: "nowrap" }}>{a.time}</div>
                    {!a.resolved && (
                      <button onClick={() => handleResolve(a.id)} style={{
                        background: "rgba(34,197,94,0.1)", border: "1px solid rgba(34,197,94,0.3)",
                        color: "#22c55e", borderRadius: 6, padding: "4px 12px", cursor: "pointer", fontSize: 12,
                      }}>Resolve</button>
                    )}
                    {a.resolved && <span style={{ fontSize: 12, color: "#374151" }}>Resolved</span>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ── AUDIT TRAIL TAB ── */}
        {tab === "audit" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
              <input placeholder="🔍 Filter by user, action, or resource..." style={{
                flex: 1, background: "rgba(255,255,255,0.05)", border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: 8, padding: "8px 14px", color: "#e2e8f0", fontSize: 13,
                outline: "none",
              }} />
              <button style={{
                background: "rgba(59,130,246,0.15)", border: "1px solid rgba(59,130,246,0.3)",
                color: "#93c5fd", borderRadius: 8, padding: "8px 16px", cursor: "pointer", fontSize: 13,
              }}>Export to S3 ↗</button>
            </div>

            <div style={{ background: card, border: "1px solid rgba(255,255,255,0.07)", borderRadius: 12, overflow: "hidden" }}>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ background: "rgba(255,255,255,0.04)", borderBottom: "1px solid rgba(255,255,255,0.08)" }}>
                    {["Timestamp","User","Action","Resource","Status","Anomalous"].map(h => (
                      <th key={h} style={{ textAlign: "left", padding: "10px 16px", fontSize: 11, color: "#6b7280", textTransform: "uppercase", letterSpacing: "0.06em" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {AUDIT_SAMPLE.map((row, i) => (
                    <tr key={i} style={{
                      borderBottom: "1px solid rgba(255,255,255,0.04)",
                      background: row.anomalous ? "rgba(239,68,68,0.04)" : "transparent",
                    }}>
                      <td style={{ padding: "10px 16px", fontFamily: "'DM Mono', monospace", fontSize: 12, color: "#9ca3af" }}>{row.time}</td>
                      <td style={{ padding: "10px 16px", fontFamily: "'DM Mono', monospace", color: "#93c5fd" }}>{row.user}</td>
                      <td style={{ padding: "10px 16px" }}><Badge label={row.action} color={actionColor(row.action)} /></td>
                      <td style={{ padding: "10px 16px", color: "#9ca3af" }}>{row.resource}</td>
                      <td style={{ padding: "10px 16px" }}>
                        <Badge label={row.status} color={row.status === "success" ? "#22c55e" : "#ef4444"} />
                      </td>
                      <td style={{ padding: "10px 16px" }}>
                        {row.anomalous
                          ? <span style={{ color: "#ef4444", fontSize: 13 }}>⚠ Yes</span>
                          : <span style={{ color: "#374151", fontSize: 13 }}>—</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div style={{ fontSize: 11, color: "#6b7280", display: "flex", gap: 20 }}>
              <span>📦 All logs archived to AWS S3 nightly</span>
              <span>🔐 Logs are immutable — append-only</span>
              <span>⏱ Retention: 90 days in DB, 7 years in S3 (HIPAA requirement)</span>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
