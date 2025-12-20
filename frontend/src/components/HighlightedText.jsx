import React from 'react';

function HighlightedText({ content, highlights, fakeProb }) {
  if (!content) {
    return (
      <div className="p-4 rounded-2xl border border-dashed border-white/10 bg-white/5 text-center">
        <span className="text-[10px] text-slate-500 uppercase tracking-widest">Content Analysis Pending</span>
      </div>
    );
  }

  const isFake = fakeProb > 0.5;
  
  const theme = {
    bgBase: isFake ? '239, 68, 68' : '16, 185, 129', 
    border: isFake ? 'border-red-500/40' : 'border-emerald-500/40',
  };

  const sentences = content
    .replace(/\n/g, ' ')
    .split('.')
    .filter((s) => s.trim().length > 0)
    .map((s) => `${s.trim()}.`);

  const highlightMap = new Map();
  (highlights || []).forEach((h) => {
    highlightMap.set(h.sentence, h);
  });

  return (
    <div className="flex-1 overflow-y-auto max-h-[300px] custom-scrollbar pr-2 space-y-2">
      {sentences.map((s, idx) => {
        const h = highlightMap.get(s) || null;
        const sim = h?.sim ?? 0;
        const isMatch = sim > 0.5;
        
        const bgStyle = isMatch 
          ? { backgroundColor: `rgba(${theme.bgBase}, ${0.1 + sim * 0.15})` }
          : {};
          
        const containerClass = isMatch 
          ? `p-3 rounded-xl border ${theme.border} backdrop-blur-sm transition-all duration-500 hover:brightness-125` 
          : 'p-2 px-3 opacity-60 text-slate-400 hover:opacity-100 transition-opacity';

        return (
          <div key={`${idx}`} className={containerClass} style={bgStyle}>
            <p className={`text-xs leading-relaxed ${isMatch ? 'text-slate-100 font-medium' : ''}`}>
              {s}
            </p>
            {h && (
              <div className="mt-1.5 flex items-center gap-1.5">
                <span className={`w-1 h-1 rounded-full animate-pulse ${isFake ? 'bg-red-400' : 'bg-emerald-400'}`} />
                <span className={`text-[9px] font-bold uppercase tracking-wider ${isFake ? 'text-red-300' : 'text-emerald-300'}`}>
                  {isFake ? 'Suspicious Match' : 'Verified Source'} • {Math.round(sim * 100)}%
                </span>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

export default HighlightedText;