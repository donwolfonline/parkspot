import React from 'react';

const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 font-sans selection:bg-fuchsia-500 selection:text-white flex flex-col">
      {/* Background decoration elements */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-blue-900/30 blur-[120px] rounded-full"></div>
        <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-fuchsia-900/20 blur-[120px] rounded-full"></div>
        {/* Pixel grid overlay */}
        <div 
          className="absolute inset-0 opacity-[0.03]" 
          style={{ backgroundImage: 'linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)', backgroundSize: '32px 32px' }}
        ></div>
      </div>

      <div className="relative z-10 flex-grow flex flex-col">
        {/* Header / Nav (Optional, but adds to the aesthetic) */}
        <header className="p-6 flex justify-between items-center border-b-4 border-slate-800 bg-slate-900/80 backdrop-blur">
          <div className="font-pixel text-xl text-yellow-400 tracking-tighter drop-shadow-[0_2px_0_rgba(180,83,9,1)]">
            PARKSPOT
          </div>
          <div className="flex gap-4">
            <span className="font-pixel text-xs text-slate-400">SCORE 000000</span>
          </div>
        </header>

        {/* Hero Section */}
        <main className="flex-grow flex flex-col items-center justify-center text-center px-4 py-20">
          <div className="inline-block mb-6 px-4 py-2 bg-slate-800 border-4 border-slate-700 rounded shadow-[4px_4px_0_0_rgba(0,0,0,0.5)]">
            <span className="font-pixel text-xs text-fuchsia-400 uppercase tracking-widest animate-pulse">Insert Coin to Play</span>
          </div>
          
          <h1 className="font-pixel text-4xl md:text-6xl text-white mb-8 leading-tight drop-shadow-[0_4px_0_rgba(30,58,138,1)]">
            Level Up Your<br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 to-orange-500 drop-shadow-[0_4px_0_rgba(180,83,9,1)]">
              Parking
            </span> 🍄
          </h1>
          
          <p className="text-xl md:text-2xl text-slate-300 max-w-2xl mb-12 font-medium tracking-wide">
            Swap spots. Earn coins. <br className="hidden md:block" />
            Defeat the final boss: <span className="text-red-400 font-bold">City Traffic.</span>
          </p>

          <div className="flex flex-col sm:flex-row gap-6">
            <button className="group relative font-pixel text-sm uppercase px-8 py-4 bg-green-500 text-white border-4 border-green-700 hover:bg-green-400 hover:-translate-y-1 active:translate-y-1 active:shadow-none transition-all shadow-[0_6px_0_0_rgb(21,128,61)]">
              Press Start
              <span className="block text-[10px] text-green-200 mt-2">(Login)</span>
            </button>
            <button className="group relative font-pixel text-sm uppercase px-8 py-4 bg-blue-500 text-white border-4 border-blue-700 hover:bg-blue-400 hover:-translate-y-1 active:translate-y-1 active:shadow-none transition-all shadow-[0_6px_0_0_rgb(29,78,216)]">
              Create Player
              <span className="block text-[10px] text-blue-200 mt-2">(Sign Up)</span>
            </button>
          </div>
        </main>

        {/* Features / Levels Section */}
        <section className="py-20 px-4 bg-slate-900 border-t-8 border-slate-800">
          <div className="max-w-6xl mx-auto">
            <h2 className="font-pixel text-2xl md:text-3xl text-center mb-16 text-cyan-400 drop-shadow-[0_2px_0_rgba(8,145,178,1)]">
              WORLD 1: SELECT LEVEL
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
              {/* Level 1 */}
              <div className="bg-slate-800 border-4 border-slate-600 p-6 shadow-[8px_8px_0_0_rgba(15,23,42,1)] hover:border-yellow-400 transition-colors group">
                <div className="flex justify-between items-center mb-4 border-b-4 border-slate-700 pb-4">
                  <h3 className="font-pixel text-lg text-yellow-400">Level 1</h3>
                  <span className="text-3xl filter grayscale group-hover:grayscale-0 transition-all">🪙</span>
                </div>
                <p className="text-slate-300 text-lg font-medium">
                  Leave a spot, grab a coin.
                </p>
              </div>

              {/* Level 2 */}
              <div className="bg-slate-800 border-4 border-slate-600 p-6 shadow-[8px_8px_0_0_rgba(15,23,42,1)] hover:border-green-400 transition-colors group">
                <div className="flex justify-between items-center mb-4 border-b-4 border-slate-700 pb-4">
                  <h3 className="font-pixel text-lg text-green-400">Level 2</h3>
                  <span className="text-3xl filter grayscale group-hover:grayscale-0 transition-all">🚗</span>
                </div>
                <p className="text-slate-300 text-lg font-medium">
                  Claim a spot, spend a coin.
                </p>
              </div>

              {/* Level 3 */}
              <div className="bg-slate-800 border-4 border-slate-600 p-6 shadow-[8px_8px_0_0_rgba(15,23,42,1)] hover:border-fuchsia-400 transition-colors group">
                <div className="flex justify-between items-center mb-4 border-b-4 border-slate-700 pb-4">
                  <h3 className="font-pixel text-lg text-fuchsia-400">Level 3</h3>
                  <span className="text-3xl filter grayscale group-hover:grayscale-0 transition-all">🍄</span>
                </div>
                <p className="text-slate-300 text-lg font-medium">
                  Ask the AI Toad for real-time routing.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className="py-8 text-center bg-black border-t-4 border-slate-800">
          <p className="font-pixel text-[10px] text-slate-500">
            © 2026 PARKSPOT ENTERTAINMENT SYSTEM
          </p>
        </footer>
      </div>
    </div>
  );
};

export default LandingPage;
