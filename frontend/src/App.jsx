import React, { useState } from 'react';
import CredChecker from './components/CredChecker.jsx';
import ResultCard from './components/ResultCard.jsx';
import HighlightedText from './components/HighlightedText.jsx';
import MatchList from './components/MatchList.jsx';

const API_BASE = (import.meta && import.meta.env && import.meta.env.VITE_API_BASE) || 'http://localhost:8000';

function App() {
  const [inputMode, setInputMode] = useState('url');
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const handleModeSwitch = (newMode) => {
    setInputMode(newMode);
    setUrl(''); setTitle(''); setContent('');
    setResult(null); setError('');
  };

  const handleAnalyze = async () => {
    setError(''); setResult(null);
    if (inputMode === 'url' && (!url || !url.startsWith("http"))) { setError('Enter valid URL'); return; }
    if (inputMode === 'text' && !content.trim()) { setError('Paste text'); return; }

    setLoading(true);
    try {
      let finalTitle = title, finalContent = content, finalDomain = "";
      if (inputMode === "url") {
        const res = await fetch(`${API_BASE}/fetch-url`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url }) });
        if (!res.ok) throw new Error("URL fetch failed");
        const data = await res.json();
        finalTitle = data.title; finalContent = data.content; finalDomain = data.domain;
      }

      const analyzeRes = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: inputMode === "url" ? url : null,
          title: inputMode === "text" ? title : finalTitle,
          content: inputMode === "text" ? content : finalContent,
        }),
      });

      if (!analyzeRes.ok) throw new Error("Analysis failed");
      const analyzeData = await analyzeRes.json();
      
      setResult({
       ...analyzeData,
       content: inputMode === "text" ? content : finalContent,
       domain: inputMode === "text" ? "user-input" : finalDomain,
      });
    } catch (err) { 
      setError(err.message || "An unexpected error occurred"); 
    } finally { 
      setLoading(false); 
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0c10] text-slate-50 flex flex-col font-sans selection:bg-emerald-500/30 relative overflow-x-hidden">
      
      {/* Ambient Background Glows */}
      <div className="fixed top-0 left-1/4 w-96 h-96 bg-emerald-500/10 rounded-full blur-[128px] pointer-events-none" />
      <div className="fixed bottom-0 right-1/4 w-96 h-96 bg-blue-500/10 rounded-full blur-[128px] pointer-events-none" />

      {/* Glass Header */}
      <header className="border-b border-white/5 bg-slate-900/30 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-3 h-3 rounded-full bg-emerald-400 shadow-[0_0_10px_rgba(52,211,153,0.5)] animate-pulse" />
            <h1 className="text-sm font-black tracking-[0.3em] text-slate-100 uppercase">
              Fake News Detector
            </h1>
          </div>
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest border border-white/10 bg-white/5 rounded-full px-3 py-1">
            V2.0 Integrated
          </span>
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto w-full px-6 py-10 flex flex-col gap-10 relative z-10">
        {/* Input Section (Centered) */}
        <div className="max-w-2xl mx-auto w-full">
          <CredChecker 
            inputMode={inputMode} 
            setInputMode={handleModeSwitch} 
            url={url} 
            setUrl={setUrl} 
            title={title} 
            setTitle={setTitle} 
            content={content} 
            setContent={setContent} 
            loading={loading} 
            onAnalyze={handleAnalyze} 
          />
        </div>
        
        {error && (
          <div className="max-w-2xl mx-auto w-full rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-200 flex items-center justify-center backdrop-blur-md">
            ⚠️ {error}
          </div>
        )}

        {/* Results Section: Rule of 3s Layout */}
        {result && !loading && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-in fade-in slide-in-from-bottom-8 duration-700">
            
            {/* Column 1: The Verdict (Score) */}
            <div className="space-y-6">
              <ResultCard result={result} />
            </div>

            {/* Column 2: The Analysis (Why) */}
            <div className="space-y-6 h-full flex flex-col">
               <section className="flex-1 rounded-3xl border border-white/5 bg-slate-900/40 backdrop-blur-md p-6 flex flex-col gap-4">
                <div className="flex items-center gap-2 mb-2">
                  <svg className="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                  <h2 className="text-xs font-bold uppercase tracking-widest text-slate-400">AI Reasoning</h2>
                </div>
                
                {/* Tokens */}
                <div className="flex flex-wrap gap-2 mb-4">
                  {result.explanation?.top_tokens?.map((t) => (
                    <div key={t.token} className="flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-[11px] transition-colors hover:bg-white/10 cursor-default">
                      <span className="text-slate-200 font-medium">{t.token}</span>
                      <div className="h-1 w-8 rounded-full bg-slate-700 overflow-hidden">
                        <div className="h-full bg-emerald-400" style={{ width: `${Math.min(1, t.weight) * 100}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                {/* Highlights */}
                <HighlightedText 
                  content={result.content} 
                  highlights={result.highlights || []} 
                  fakeProb={1.0 - result.credibility}
                />
              </section>
            </div>

            {/* Column 3: The Evidence (Sources) */}
            <div className="space-y-6">
              <MatchList candidates={result.candidates} />
            </div>

          </div>
        )}
      </main>
    </div>
  );
}

export default App;