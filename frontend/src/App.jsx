import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  Bell,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  FileSearch,
  Home,
  LayoutDashboard,
  Lock,
  PackageCheck,
  Play,
  PlusCircle,
  RotateCcw,
  Search,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react';

const PAGES = [
  { id: 'landing', label: 'Landing Page', icon: Home },
  { id: 'dashboard', label: 'User Dashboard', icon: LayoutDashboard },
  { id: 'report-lost', label: 'Report Lost Item', icon: AlertCircle },
  { id: 'report-found', label: 'Report Found Item', icon: PlusCircle },
  { id: 'results', label: 'AI Detective Results', icon: FileSearch },
  { id: 'verification', label: 'Ownership Verification', icon: Lock },
  { id: 'notifications', label: 'Notifications', icon: Bell },
  { id: 'recovery', label: 'Recovery Tracking', icon: PackageCheck },
  { id: 'admin', label: 'Admin Dashboard', icon: ShieldCheck },
];

const DEMO_STEPS = [
  'Lost Item Report',
  'Found Item Report',
  'Image Detective Analysis',
  'Smart Matching Comparison',
  'Match Score & Evidence',
  'Generate Private Question',
  'Submit Claimant Answer',
  'Verification & Admin Gate',
  'Admin Handover Approval',
  'Successful Recovery',
];

export default function App() {
  const [page, setPage] = useState('landing');
  const [stats, setStats] = useState(null);
  const [items, setItems] = useState([]);
  const [matches, setMatches] = useState([]);
  const [verifications, setVerifications] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [recoveries, setRecoveries] = useState([]);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);

  // Live Demo State
  const [demoActive, setDemoActive] = useState(false);
  const [demoStep, setDemoStep] = useState(1);
  const [demoData, setDemoData] = useState(null);
  const [demoVerif, setDemoVerif] = useState(null);
  const [demoAnswer, setDemoAnswer] = useState(
    'It has a blue student ID card for Rahul Sharma and a silver library locker key inside'
  );
  const [demoRecovery, setDemoRecovery] = useState(null);

  // Form states
  const [lostForm, setLostForm] = useState({
    name: '',
    category: 'Personal Accessories',
    location: '',
    description: '',
    date_reported: new Date().toISOString().slice(0, 10),
    private_clue: '',
  });
  const [lostPreview, setLostPreview] = useState(null);
  const [lostFile, setLostFile] = useState(null);

  const [foundForm, setFoundForm] = useState({
    name: '',
    category: 'Personal Accessories',
    location: '',
    description: '',
    date_reported: new Date().toISOString().slice(0, 10),
  });
  const [foundPreview, setFoundPreview] = useState(null);
  const [foundFile, setFoundFile] = useState(null);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const refreshAll = async () => {
    try {
      const [sRes, iRes, mRes, vRes, nRes, rRes] = await Promise.all([
        fetch('/api/dashboard/stats').then((r) => r.json()),
        fetch('/api/items').then((r) => r.json()),
        fetch('/api/matches').then((r) => r.json()),
        fetch('/api/verifications').then((r) => r.json()),
        fetch('/api/notifications').then((r) => r.json()),
        fetch('/api/recoveries').then((r) => r.json()),
      ]);
      setStats(sRes);
      setItems(iRes.items || []);
      setMatches(mRes.matches || []);
      setVerifications(vRes.verifications || []);
      setNotifications(nRes.notifications || []);
      setRecoveries(rRes.recoveries || []);
    } catch (err) {
      console.error('Failed to refresh data:', err);
    }
  };

  useEffect(() => {
    refreshAll();
  }, []);

  const handleStartLiveDemo = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/demo/start', { method: 'POST' });
      const data = await res.json();
      setDemoData(data);
      setDemoVerif(null);
      setDemoRecovery(null);
      setDemoActive(true);
      setDemoStep(1);
      await refreshAll();
      showToast('Live Demo started: College Library Black Leather Wallet scenario!');
    } finally {
      setLoading(false);
    }
  };

  const handleResetDemo = async () => {
    setLoading(true);
    try {
      await fetch('/api/demo/reset', { method: 'POST' });
      setDemoActive(false);
      setDemoData(null);
      setDemoVerif(null);
      setDemoRecovery(null);
      setDemoStep(1);
      await refreshAll();
      showToast('Demo state reset.');
    } finally {
      setLoading(false);
    }
  };

  const handleDemoGenerateQuestion = async () => {
    if (!demoData?.match?.id) return;
    setLoading(true);
    try {
      const res = await fetch('/api/verifications/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ match_id: demoData.match.id }),
      });
      const data = await res.json();
      setDemoVerif(data.verification);
      await refreshAll();
      setDemoStep(7);
    } finally {
      setLoading(false);
    }
  };

  const handleDemoSubmitAnswer = async () => {
    if (!demoVerif?.id) return;
    setLoading(true);
    try {
      const res = await fetch('/api/verifications/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ verification_id: demoVerif.id, claimant_answer: demoAnswer }),
      });
      const data = await res.json();
      setDemoVerif(data.verification);
      await refreshAll();
      setDemoStep(8);
    } finally {
      setLoading(false);
    }
  };

  const handleDemoAdminApprove = async () => {
    if (!demoVerif?.id) return;
    setLoading(true);
    try {
      const res = await fetch('/api/admin/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ verification_id: demoVerif.id, admin_name: 'Campus Admin', decision: 'approved' }),
      });
      const data = await res.json();
      setDemoRecovery(data.recovery);
      await refreshAll();
      setDemoStep(10);
      showToast('Handover approved! Item recovered.');
    } finally {
      setLoading(false);
    }
  };

  const submitLostItem = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const fd = new FormData();
      Object.entries(lostForm).forEach(([k, v]) => fd.append(k, v));
      if (lostFile) fd.append('image', lostFile);
      const res = await fetch('/api/items/lost', { method: 'POST', body: fd });
      if (!res.ok) throw new Error('Failed to submit lost item');
      await refreshAll();
      showToast('Lost item reported & analyzed by AI Detective!');
      setPage('results');
    } catch (err) {
      showToast(err.message);
    } finally {
      setLoading(false);
    }
  };

  const submitFoundItem = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const fd = new FormData();
      Object.entries(foundForm).forEach(([k, v]) => fd.append(k, v));
      if (foundFile) fd.append('image', foundFile);
      const res = await fetch('/api/items/found', { method: 'POST', body: fd });
      if (!res.ok) throw new Error('Failed to submit found item');
      await refreshAll();
      showToast('Found item logged & Smart Matching executed!');
      setPage('results');
    } catch (err) {
      showToast(err.message);
    } finally {
      setLoading(false);
    }
  };

  const renderAgentMonitor = () => {
    const statuses = stats?.agent_monitor?.statuses || {};
    const logs = stats?.agent_monitor?.logs || [];
    return (
      <div className="white-card" style={{ marginTop: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Activity size={18} color="#7c3aed" /> AI Agent Monitor
          </h3>
          <span className="badge badge-blue">
            DB: {stats?.database_mode === 'mongodb' ? 'MongoDB' : 'Local Dev Fallback'}
          </span>
        </div>
        <div className="stats-grid" style={{ marginBottom: 16 }}>
          {Object.entries(statuses).map(([name, status]) => (
            <div key={name} style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: 12, color: '#64748b', fontWeight: 600 }}>{name}</div>
              <div style={{ fontSize: 15, fontWeight: 700, color: '#2563eb', marginTop: 4 }}>{status}</div>
            </div>
          ))}
        </div>
        <h4 style={{ fontSize: 13, color: '#475569', marginBottom: 8 }}>Recent Agent Activity Logs</h4>
        <div style={{ maxHeight: 180, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 6 }}>
          {logs.length === 0 ? (
            <div style={{ fontSize: 13, color: '#94a3b8' }}>No agent activity yet. Start Live Demo or report an item.</div>
          ) : (
            logs.slice(0, 8).map((log) => (
              <div key={log.id} style={{ fontSize: 12.5, padding: '8px 10px', background: '#f1f5f9', borderRadius: 8 }}>
                <strong>{log.agent}</strong> — {log.action} <span style={{ color: '#6d28d9' }}>({log.result})</span>
              </div>
            ))
          )}
        </div>
      </div>
    );
  };

  const renderLiveDemoPanel = () => {
    if (!demoActive || !demoData) return null;
    const { lost_item, found_item, match } = demoData;
    return (
      <div className="white-card" style={{ marginBottom: 24, border: '2px solid #7c3aed' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12, marginBottom: 16 }}>
          <div>
            <span className="badge badge-purple">LIVE HACKATHON DEMO MODE</span>
            <h2 style={{ marginTop: 6 }}>
              Step {demoStep} of 10: {DEMO_STEPS[demoStep - 1]}
            </h2>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button className="btn-secondary" style={{ color: '#0f172a', borderColor: '#cbd5e1' }} disabled={demoStep <= 1} onClick={() => setDemoStep((s) => Math.max(1, s - 1))}>
              <ChevronLeft size={15} /> Previous
            </button>
            <button className="btn-secondary" style={{ color: '#0f172a', borderColor: '#cbd5e1' }} disabled={demoStep >= 10} onClick={() => setDemoStep((s) => Math.min(10, s + 1))}>
              Next <ChevronRight size={15} />
            </button>
            <button className="btn-secondary" style={{ color: '#0f172a', borderColor: '#cbd5e1' }} onClick={handleStartLiveDemo}>
              <RotateCcw size={15} /> Restart Workflow
            </button>
            <button className="btn-secondary" style={{ color: '#ef4444', borderColor: '#fecaca' }} onClick={handleResetDemo}>
              Reset Demo
            </button>
          </div>
        </div>

        {/* Progress Bar */}
        <div style={{ display: 'flex', gap: 4, marginBottom: 20 }}>
          {DEMO_STEPS.map((label, idx) => (
            <div
              key={label}
              title={label}
              onClick={() => setDemoStep(idx + 1)}
              style={{
                flex: 1,
                height: 8,
                borderRadius: 4,
                cursor: 'pointer',
                background: idx + 1 <= demoStep ? 'linear-gradient(90deg, #7c3aed, #2563eb)' : '#e2e8f0',
              }}
            />
          ))}
        </div>

        {demoStep === 1 && (
          <div>
            <h3>Lost Item Report (Student)</h3>
            <p style={{ color: '#64748b', marginBottom: 12 }}>A student lost their wallet in the College Library.</p>
            <div className="grid-2">
              <div>
                <p><strong>Name:</strong> {lost_item.name}</p>
                <p><strong>Category:</strong> {lost_item.category}</p>
                <p><strong>Location:</strong> {lost_item.location}</p>
                <p><strong>Description:</strong> {lost_item.description}</p>
                <p><strong>Date:</strong> {lost_item.date}</p>
                <p className="badge badge-amber" style={{ marginTop: 8 }}>Private Ownership Clue: Hidden for Security</p>
              </div>
              <img src={lost_item.image_url} alt="Lost Wallet" style={{ maxWidth: 280, borderRadius: 12, border: '1px solid #cbd5e1' }} />
            </div>
          </div>
        )}

        {demoStep === 2 && (
          <div>
            <h3>Found Item Report (Library Desk)</h3>
            <div className="grid-2" style={{ marginTop: 12 }}>
              <div>
                <p><strong>Name:</strong> {found_item.name}</p>
                <p><strong>Category:</strong> {found_item.category}</p>
                <p><strong>Location:</strong> {found_item.location}</p>
                <p><strong>Description:</strong> {found_item.description}</p>
              </div>
              <img src={found_item.image_url} alt="Found Wallet" style={{ maxWidth: 280, borderRadius: 12, border: '1px solid #cbd5e1' }} />
            </div>
          </div>
        )}

        {demoStep === 3 && (
          <div>
            <h3>Agent 1 — Image Detective Analysis</h3>
            <div className="grid-2" style={{ marginTop: 12 }}>
              {[lost_item, found_item].map((it) => (
                <div key={it.id} style={{ padding: 14, background: '#f8fafc', borderRadius: 12, border: '1px solid #e2e8f0' }}>
                  <h4>{it.name} ({it.type.toUpperCase()})</h4>
                  <p><strong>Mode:</strong> {it.image_analysis?.mode}</p>
                  <p><strong>Object:</strong> {it.image_analysis?.object_type}</p>
                  <p><strong>Color:</strong> {it.image_analysis?.color}</p>
                  <p style={{ fontSize: 13, color: '#475569', marginTop: 6 }}>{it.image_analysis?.image_description}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {demoStep === 4 && (
          <div>
            <h3>Agent 2 — Smart Matching Comparison</h3>
            <p style={{ marginTop: 8 }}>Comparing descriptions, categories, locations, dates, and image evidence:</p>
            <ul style={{ marginTop: 10, paddingLeft: 20 }}>
              <li><strong>Category:</strong> {match.evidence?.category_match ? 'Exact Match' : 'Different'}</li>
              <li><strong>Locations:</strong> {match.evidence?.location_lost} vs {match.evidence?.location_found}</li>
              <li><strong>Days Apart:</strong> {match.evidence?.days_apart}</li>
              <li><strong>Shared Keywords:</strong> {(match.evidence?.shared_keywords || []).join(', ')}</li>
              <li><strong>Visual Matching Used:</strong> {match.visual_matching_used ? 'Yes (Gemini Vision)' : 'No (Transparent Fallback)'}</li>
            </ul>
          </div>
        )}

        {demoStep === 5 && (
          <div>
            <h3>Match Score & Explainable Evidence</h3>
            <div style={{ fontSize: 36, fontWeight: 800, color: '#7c3aed', margin: '10px 0' }}>{match.confidence}% Confidence</div>
            <ul style={{ paddingLeft: 20 }}>
              {(match.reasons || []).map((r, i) => <li key={i}>{r}</li>)}
            </ul>
            <button className="btn-primary" style={{ marginTop: 16 }} onClick={() => setDemoStep(6)}>
              Proceed to Ownership Verification
            </button>
          </div>
        )}

        {demoStep === 6 && (
          <div>
            <h3>Agent 3 — Ownership Verification</h3>
            <p style={{ margin: '10px 0' }}>Generate a private ownership question without revealing the hidden clue.</p>
            <button className="btn-primary" onClick={handleDemoGenerateQuestion} disabled={loading}>
              <Lock size={15} /> Generate Private Question
            </button>
          </div>
        )}

        {demoStep === 7 && (
          <div>
            <h3>Submit Claimant Answer</h3>
            <p style={{ margin: '10px 0', fontWeight: 600 }}>{demoVerif?.question}</p>
            <div className="form-group">
              <label>Your Answer (as Claimant)</label>
              <textarea rows={3} value={demoAnswer} onChange={(e) => setDemoAnswer(e.target.value)} />
            </div>
            <button className="btn-primary" onClick={handleDemoSubmitAnswer} disabled={loading}>
              Submit Answer for Verification
            </button>
          </div>
        )}

        {demoStep === 8 && (
          <div>
            <h3>Verification Result & Admin Approval Gate</h3>
            <p><strong>Status:</strong> <span className="badge badge-blue">{demoVerif?.status}</span></p>
            <p style={{ marginTop: 8 }}><strong>Score:</strong> {demoVerif?.match_score}%</p>
            <p style={{ marginTop: 8 }}><strong>Reason:</strong> {demoVerif?.reason}</p>
            <p style={{ marginTop: 8, color: '#b45309', fontWeight: 600 }}>Human Admin Approval is required before item handover.</p>
            <button className="btn-primary" style={{ marginTop: 14 }} onClick={() => setDemoStep(9)}>
              Go to Admin Approval
            </button>
          </div>
        )}

        {demoStep === 9 && (
          <div>
            <h3>Admin Handover Approval</h3>
            <p style={{ margin: '10px 0' }}>Review the verified claim and approve the physical handover.</p>
            <button className="btn-primary" onClick={handleDemoAdminApprove} disabled={loading}>
              <ShieldCheck size={15} /> Approve Handover as Campus Admin
            </button>
          </div>
        )}

        {demoStep === 10 && (
          <div style={{ textAlign: 'center', padding: 16 }}>
            <CheckCircle2 size={48} color="#10b981" style={{ margin: '0 auto' }} />
            <h2 style={{ marginTop: 10, color: '#047857' }}>Item Successfully Recovered!</h2>
            <p style={{ color: '#475569', marginTop: 6 }}>
              {demoRecovery?.handover_notes || 'Black Leather Wallet has been handed over to the verified owner.'}
            </p>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Search size={20} /></div>
          <div>
            <h1>Lost & Found Detective</h1>
            <p>Lost Something? Let AI Find It.</p>
          </div>
        </div>
        {PAGES.map((p) => {
          const Icon = p.icon;
          return (
            <button key={p.id} className={`nav-btn ${page === p.id ? 'active' : ''}`} onClick={() => setPage(p.id)}>
              <Icon size={17} /> {p.label}
            </button>
          );
        })}
      </aside>

      <main className="main-area">
        <div className="topbar">
          <div>
            <h2 style={{ fontSize: 22, fontWeight: 800 }}>
              {PAGES.find((p) => p.id === page)?.label}
            </h2>
            <p style={{ fontSize: 13, color: '#94a3b8' }}>
              Multi-Agent AI Lost & Found Platform • {stats?.gemini_configured ? 'Gemini Vision Active' : 'Transparent Metadata Fallback'}
            </p>
          </div>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <button className="btn-primary" onClick={handleStartLiveDemo} disabled={loading}>
              <Play size={16} /> START LIVE DEMO
            </button>
            <button className="btn-secondary" onClick={handleResetDemo} disabled={loading}>
              <RotateCcw size={15} /> Reset Demo
            </button>
          </div>
        </div>

        {renderLiveDemoPanel()}

        {page === 'landing' && (
          <div className="white-card">
            <span className="badge badge-purple">AI-POWERED CAMPUS RECOVERY</span>
            <h1 style={{ fontSize: 34, fontWeight: 800, marginTop: 12 }}>
              The Lost & Found Detective
            </h1>
            <p style={{ fontSize: 16, color: '#475569', marginTop: 8, maxWidth: 680 }}>
              "Lost Something? Let AI Find It." Four specialized AI agents work together to analyze item images,
              compute explainable match confidence, verify ownership via private clues, and coordinate safe handovers.
            </p>
            <div style={{ display: 'flex', gap: 12, marginTop: 20, flexWrap: 'wrap' }}>
              <button className="btn-primary" onClick={handleStartLiveDemo}><Play size={16} /> START LIVE DEMO</button>
              <button className="btn-secondary" style={{ color: '#0f172a', borderColor: '#cbd5e1' }} onClick={() => setPage('report-lost')}>Report Lost Item</button>
              <button className="btn-secondary" style={{ color: '#0f172a', borderColor: '#cbd5e1' }} onClick={() => setPage('report-found')}>Report Found Item</button>
            </div>
          </div>
        )}

        {page === 'dashboard' && (
          <>
            <div className="stats-grid">
              <div className="stat-card"><div><div className="stat-label">Total Lost Items</div><div className="stat-value">{stats?.total_lost ?? 0}</div></div><AlertCircle color="#ef4444" /></div>
              <div className="stat-card"><div><div className="stat-label">Total Found Items</div><div className="stat-value">{stats?.total_found ?? 0}</div></div><PlusCircle color="#2563eb" /></div>
              <div className="stat-card"><div><div className="stat-label">AI Potential Matches</div><div className="stat-value">{stats?.potential_matches ?? 0}</div></div><Sparkles color="#7c3aed" /></div>
              <div className="stat-card"><div><div className="stat-label">Successfully Recovered</div><div className="stat-value">{stats?.recovered_items ?? 0}</div></div><PackageCheck color="#10b981" /></div>
            </div>
            <div className="grid-2">
              <div className="white-card">
                <h3>Recent Reports</h3>
                {(stats?.recent_reports || []).map((it) => (
                  <div key={it.id} style={{ padding: '10px 0', borderBottom: '1px solid #f1f5f9', display: 'flex', justifyContent: 'space-between' }}>
                    <div><strong>{it.name}</strong> <span style={{ fontSize: 12, color: '#64748b' }}>({it.location})</span></div>
                    <span className={`badge ${it.type === 'lost' ? 'badge-amber' : 'badge-blue'}`}>{it.type}</span>
                  </div>
                ))}
              </div>
              <div className="white-card">
                <h3>Latest Match Results</h3>
                {(stats?.latest_matches || []).map((m) => (
                  <div key={m.id} style={{ padding: '10px 0', borderBottom: '1px solid #f1f5f9', display: 'flex', justifyContent: 'space-between' }}>
                    <div><strong>{m.lost_item_name}</strong> ↔ {m.found_item_name}</div>
                    <span className="badge badge-purple">{m.confidence}%</span>
                  </div>
                ))}
              </div>
            </div>
            {renderAgentMonitor()}
          </>
        )}

        {page === 'report-lost' && (
          <div className="white-card" style={{ maxWidth: 640 }}>
            <h3 style={{ marginBottom: 16 }}>Report a Lost Item</h3>
            <form onSubmit={submitLostItem}>
              <div className="form-group"><label>Item Name</label><input required value={lostForm.name} onChange={(e) => setLostForm({ ...lostForm, name: e.target.value })} placeholder="e.g., Black Leather Wallet" /></div>
              <div className="form-group"><label>Category</label><input required value={lostForm.category} onChange={(e) => setLostForm({ ...lostForm, category: e.target.value })} /></div>
              <div className="form-group"><label>Location Lost</label><input required value={lostForm.location} onChange={(e) => setLostForm({ ...lostForm, location: e.target.value })} placeholder="e.g., College Library" /></div>
              <div className="form-group"><label>Public Description</label><textarea required rows={3} value={lostForm.description} onChange={(e) => setLostForm({ ...lostForm, description: e.target.value })} /></div>
              <div className="form-group"><label>Private Ownership Clue (Hidden from Public)</label><input required value={lostForm.private_clue} onChange={(e) => setLostForm({ ...lostForm, private_clue: e.target.value })} placeholder="e.g., Blue student ID card inside" /></div>
              <div className="form-group">
                <label>Reference Image (Optional)</label>
                <input type="file" accept="image/*" onChange={(e) => { const f = e.target.files?.[0]; setLostFile(f); if (f) setLostPreview(URL.createObjectURL(f)); }} />
                {lostPreview && <img src={lostPreview} alt="Preview" style={{ maxWidth: 200, marginTop: 8, borderRadius: 10 }} />}
              </div>
              <button className="btn-primary" type="submit" disabled={loading}><Upload size={15} /> Submit Lost Report</button>
            </form>
          </div>
        )}

        {page === 'report-found' && (
          <div className="white-card" style={{ maxWidth: 640 }}>
            <h3 style={{ marginBottom: 16 }}>Report a Found Item</h3>
            <form onSubmit={submitFoundItem}>
              <div className="form-group"><label>Item Name</label><input required value={foundForm.name} onChange={(e) => setFoundForm({ ...foundForm, name: e.target.value })} placeholder="e.g., Black Wallet" /></div>
              <div className="form-group"><label>Category</label><input required value={foundForm.category} onChange={(e) => setFoundForm({ ...foundForm, category: e.target.value })} /></div>
              <div className="form-group"><label>Location Found</label><input required value={foundForm.location} onChange={(e) => setFoundForm({ ...foundForm, location: e.target.value })} placeholder="e.g., College Library" /></div>
              <div className="form-group"><label>Description</label><textarea required rows={3} value={foundForm.description} onChange={(e) => setFoundForm({ ...foundForm, description: e.target.value })} /></div>
              <div className="form-group">
                <label>Found Item Photo (Optional)</label>
                <input type="file" accept="image/*" onChange={(e) => { const f = e.target.files?.[0]; setFoundFile(f); if (f) setFoundPreview(URL.createObjectURL(f)); }} />
                {foundPreview && <img src={foundPreview} alt="Preview" style={{ maxWidth: 200, marginTop: 8, borderRadius: 10 }} />}
              </div>
              <button className="btn-primary" type="submit" disabled={loading}><Upload size={15} /> Submit Found Report</button>
            </form>
          </div>
        )}

        {page === 'results' && (
          <div className="white-card">
            <h3 style={{ marginBottom: 14 }}>AI Detective Match Results</h3>
            {matches.length === 0 ? <p style={{ color: '#64748b' }}>No matches yet.</p> : matches.map((m) => (
              <div key={m.id} style={{ padding: 14, border: '1px solid #e2e8f0', borderRadius: 12, marginBottom: 12 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h4>{m.lost_item_name} ↔ {m.found_item_name}</h4>
                  <span className="badge badge-purple">{m.confidence}% Confidence</span>
                </div>
                <ul style={{ marginTop: 8, paddingLeft: 18, fontSize: 13 }}>
                  {(m.reasons || []).map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            ))}
          </div>
        )}

        {page === 'verification' && (
          <div className="white-card">
            <h3>Ownership Verification</h3>
            {verifications.length === 0 ? <p style={{ color: '#64748b', marginTop: 8 }}>No verifications yet. Use Live Demo or AI Detective Results.</p> : verifications.map((v) => (
              <div key={v.id} style={{ padding: 14, border: '1px solid #e2e8f0', borderRadius: 12, marginTop: 12 }}>
                <p><strong>Item:</strong> {v.item_name}</p>
                <p><strong>Question:</strong> {v.question}</p>
                <p><strong>Status:</strong> <span className="badge badge-blue">{v.status}</span></p>
              </div>
            ))}
          </div>
        )}

        {page === 'notifications' && (
          <div className="white-card">
            <h3>Notifications</h3>
            {notifications.map((n) => (
              <div key={n.id} style={{ padding: 12, borderBottom: '1px solid #f1f5f9' }}>
                <strong>{n.title}</strong>
                <p style={{ fontSize: 13, color: '#475569' }}>{n.message}</p>
              </div>
            ))}
          </div>
        )}

        {page === 'recovery' && (
          <div className="white-card">
            <h3>Recovery Tracking</h3>
            {recoveries.length === 0 ? <p style={{ color: '#64748b', marginTop: 8 }}>No completed recoveries yet.</p> : recoveries.map((r) => (
              <div key={r.id} style={{ padding: 14, border: '1px solid #d1fae5', background: '#ecfdf5', borderRadius: 12, marginTop: 12 }}>
                <h4>{r.item_name} — {r.status}</h4>
                <p style={{ fontSize: 13 }}>{r.handover_notes}</p>
              </div>
            ))}
          </div>
        )}

        {page === 'admin' && (
          <div className="white-card">
            <h3>Admin Dashboard — Pending Approvals</h3>
            {verifications.map((v) => (
              <div key={v.id} style={{ padding: 14, border: '1px solid #e2e8f0', borderRadius: 12, marginTop: 12, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <strong>{v.item_name}</strong> — Score: {v.match_score}% ({v.status})
                </div>
                {v.status !== 'approved_by_admin' && (
                  <button className="btn-primary" onClick={async () => {
                    await fetch('/api/admin/approve', {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify({ verification_id: v.id, admin_name: 'Campus Admin', decision: 'approved' }),
                    });
                    await refreshAll();
                    showToast('Approved handover!');
                  }}>Approve Handover</button>
                )}
              </div>
            ))}
          </div>
        )}
      </main>

      {toast && <div className="toast"><Eye size={16} color="#a78bfa" /> {toast}</div>}
    </div>
  );
}
