import React from 'react';

function CredChecker({
  inputMode,
  setInputMode,
  url,
  setUrl,
  title,
  setTitle,
  content,
  setContent,
  loading,
  onAnalyze,
}) {
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!loading) onAnalyze();
  };

  return (
    <section className="relative group">
      {/* Glow Effect behind the card */}
      <div className="absolute -inset-0.5 bg-gradient-to-r from-emerald-500 to-blue-500 rounded-3xl opacity-20 blur transition duration-1000 group-hover:opacity-40 group-hover:duration-200"></div>
      
      <div className="relative rounded-3xl border border-white/10 bg-[#0f1218]/80 backdrop-blur-xl p-2 shadow-2xl">
        
        {/* Segmented Control Tabs */}
        <div className="flex p-1 bg-black/20 rounded-2xl mb-4">
          {['url', 'text'].map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setInputMode(mode)}
              className={`flex-1 py-2.5 rounded-xl text-xs font-bold uppercase tracking-widest transition-all duration-300 ${
                inputMode === mode
                  ? 'bg-emerald-500/10 text-emerald-400 shadow-sm border border-emerald-500/20'
                  : 'text-slate-500 hover:text-slate-300 hover:bg-white/5'
              }`}
            >
              {mode === 'url' ? 'Check URL' : 'Paste Text'}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="px-4 pb-4 space-y-5">
          {inputMode === 'url' && (
            <div className="space-y-2">
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="Paste article link here..."
                className="w-full bg-black/20 border border-white/5 rounded-xl px-4 py-4 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/50 transition-all"
              />
            </div>
          )}

          {inputMode === 'text' && (
            <div className="space-y-3">
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Headline (Optional)"
                className="w-full bg-black/20 border border-white/5 rounded-xl px-4 py-3 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/50 transition-all"
              />
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                rows={5}
                placeholder="Paste the news content here to analyze..."
                className="w-full bg-black/20 border border-white/5 rounded-xl px-4 py-3 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/50 transition-all resize-none"
              />
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={loading}
              className="group/btn relative overflow-hidden rounded-xl bg-slate-100 px-8 py-3 text-xs font-black uppercase tracking-widest text-slate-900 transition-all hover:bg-white hover:scale-[1.02] active:scale-[0.98] disabled:opacity-50 disabled:pointer-events-none"
            >
              <span className="relative z-10 flex items-center gap-2">
                {loading ? 'Analyzing...' : 'Detect Fake News'}
                {!loading && <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M14 5l7 7m0 0l-7 7m7-7H3"></path></svg>}
              </span>
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}

export default CredChecker;