import React from 'react';

function ResultCard({ result }) {
  if (!result) return null;

  const { credibility } = result;
  const credScore = Math.round(credibility * 100);
  const fakePercent = 100 - credScore;

  // Verdict Logic
  let status = "UNCERTAIN";
  let colorText = "text-yellow-400";
  let bgGradient = "from-yellow-500/20 via-yellow-500/5 to-transparent";
  let borderColor = "border-yellow-500/30";
  let barColor = "bg-yellow-500";

  if (credibility < 0.50) {
    status = "LIKELY FAKE";
    colorText = "text-red-400";
    bgGradient = "from-red-500/20 via-red-500/5 to-transparent";
    borderColor = "border-red-500/30";
    barColor = "bg-red-500";
  } else {
    status = "LIKELY REAL";
    colorText = "text-emerald-400";
    bgGradient = "from-emerald-500/20 via-emerald-500/5 to-transparent";
    borderColor = "border-emerald-500/30";
    barColor = "bg-emerald-500";
  }

  return (
    <section className={`h-full flex flex-col justify-between rounded-3xl border ${borderColor} bg-gradient-to-b ${bgGradient} backdrop-blur-xl p-8 relative overflow-hidden group`}>
      
      {/* Top Row: Verdict */}
      <div className="relative z-10">
        <h2 className="text-[10px] font-bold uppercase tracking-[0.25em] text-slate-400 mb-2 opacity-80">
          System Verdict
        </h2>
        <div className={`text-4xl md:text-5xl font-black tracking-tighter ${colorText} drop-shadow-2xl`}>
          {status}
        </div>
      </div>

      {/* Center: Big Score */}
      <div className="relative z-10 py-8">
        <div className="flex items-baseline gap-1">
          <span className="text-7xl md:text-8xl font-black text-white tracking-tighter">
            {credScore}
          </span>
          <span className="text-xl font-medium text-slate-500">/100</span>
        </div>
        <p className="text-xs font-bold uppercase tracking-widest text-slate-500 mt-[-5px]">
          Trust Score
        </p>
      </div>

      {/* Bottom: Risk Meter */}
      <div className="relative z-10">
        <div className="flex justify-between text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">
          <span>Risk Level</span>
          <span>{fakePercent}%</span>
        </div>
        <div className="h-1.5 w-full bg-black/40 rounded-full overflow-hidden backdrop-blur-sm border border-white/5">
          <div 
            className={`h-full ${barColor} shadow-[0_0_15px_rgba(0,0,0,0.5)] transition-all duration-1000 ease-out`}
            style={{ width: `${fakePercent}%` }}
          />
        </div>
      </div>

      {/* Decorative Background elements */}
      <div className={`absolute -right-20 -top-20 w-64 h-64 rounded-full blur-[100px] opacity-20 ${barColor}`} />
      <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-10 mix-blend-overlay"></div>
    </section>
  );
}

export default ResultCard;