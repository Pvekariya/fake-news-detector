import React from 'react';

function MatchList({ candidates }) {
  if (!candidates || candidates.length === 0) {
    return (
      <section className="h-full rounded-3xl border border-white/5 bg-slate-900/40 backdrop-blur-md p-6 flex flex-col items-center justify-center text-center">
        <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-3">
          <svg className="w-5 h-5 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
        </div>
        <p className="text-xs text-slate-500 font-medium">No matching sources found.</p>
      </section>
    );
  }

  const getSourceIcon = (source) => {
    switch (source) {
      case 'google': 
        return <div className="w-6 h-6 rounded-lg bg-blue-500/20 flex items-center justify-center text-blue-400"><svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24"><path d="M12.48 10.92v3.28h7.84c-.24 1.84-.853 3.187-1.787 4.133-1.147 1.147-2.933 2.4-6.053 2.4-4.827 0-8.6-3.893-8.6-8.72s3.773-8.72 8.6-8.72c2.6 0 4.507 1.027 5.907 2.347l2.307-2.307C18.747 1.44 16.133 0 12.48 0 5.867 0 .307 5.387.307 12s5.56 12 12.173 12c3.573 0 6.267-1.173 8.373-3.36 2.16-2.16 2.84-5.213 2.84-7.667 0-.76-.053-1.467-.173-2.053H12.48z"/></svg></div>;
      case 'twitter': 
        return <div className="w-6 h-6 rounded-lg bg-slate-700/50 flex items-center justify-center text-white"><svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg></div>;
      default: 
        return <div className="w-6 h-6 rounded-lg bg-emerald-500/20 flex items-center justify-center text-emerald-400"><svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" /></svg></div>;
    }
  };

  return (
    <section className="h-full rounded-3xl border border-white/5 bg-slate-900/40 backdrop-blur-md p-6 flex flex-col">
      <div className="flex items-center gap-2 mb-5">
        <svg className="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" /></svg>
        <h2 className="text-xs font-bold uppercase tracking-widest text-slate-400">
          Evidence Sources
        </h2>
      </div>

      <div className="flex-1 overflow-y-auto pr-2 space-y-3 custom-scrollbar">
        {candidates.slice(0, 6).map((match, idx) => {
          const similarity = Math.round(match.sim * 100);
          
          return (
            <a 
              key={idx} 
              href={match.url} 
              target="_blank" 
              rel="noreferrer"
              className="block group/card p-3 rounded-xl bg-black/20 border border-white/5 hover:bg-white/5 hover:border-white/10 transition-all duration-300"
            >
              <div className="flex items-start gap-3">
                {getSourceIcon(match.source)}
                
                <div className="flex-1 min-w-0">
                  <div className="flex justify-between items-start">
                    <h3 className="text-xs font-semibold text-slate-200 truncate pr-2 group-hover/card:text-emerald-400 transition-colors">
                      {match.title || match.url}
                    </h3>
                    <span className="text-[10px] font-mono font-bold text-emerald-500/80 bg-emerald-500/10 px-1.5 py-0.5 rounded">
                      {similarity}%
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-500 truncate mt-0.5">
                    {match.domain || "source"}
                  </p>
                </div>
              </div>
            </a>
          );
        })}
      </div>
    </section>
  );
}

export default MatchList;