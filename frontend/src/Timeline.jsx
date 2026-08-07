import React from 'react';
import { useMissionStore } from './store';
import { Play, Pause, RotateCcw, AlertTriangle, ScanLine, CheckCircle } from 'lucide-react';
import { motion } from 'framer-motion';

export default function Timeline() {
  const t = useMissionStore(state => state.t);
  const playing = useMissionStore(state => state.playing);
  const setT = useMissionStore(state => state.setT);
  const setPlaying = useMissionStore(state => state.setPlaying);
  const playLoop = useMissionStore(state => state.playLoop);

  const togglePlay = () => {
    if (playing) {
      setPlaying(false);
    } else {
      setPlaying(true);
      // Trigger requestAnimationFrame loop
      requestAnimationFrame(playLoop);
    }
  };

  const jumpTo = (time) => {
    setPlaying(false);
    setT(time);
  };

  return (
    <div className="h-20 w-full glass-panel flex flex-col justify-center px-6 absolute bottom-0 z-50">
      <div className="flex items-center gap-4">
        {/* Play/Pause */}
        <button onClick={togglePlay} className="w-12 h-12 rounded-full bg-priCyan text-bgMain flex items-center justify-center hover:bg-white transition-colors">
          {playing ? <Pause fill="currentColor" /> : <Play fill="currentColor" className="ml-1" />}
        </button>

        <button onClick={() => jumpTo(0)} className="w-10 h-10 rounded-full bg-borderPanel flex items-center justify-center hover:bg-priCyan hover:text-bgMain transition-colors">
          <RotateCcw size={18} />
        </button>

        {/* Timeline Scrubber */}
        <div className="flex-1 relative h-2 bg-bgMain rounded-full mx-4">
          <motion.div 
            className="absolute top-0 left-0 h-full bg-priCyan rounded-full"
            style={{ width: `${(t / 600) * 100}%` }}
            transition={{ type: "tween", duration: 0.1 }}
          />
          {/* Markers */}
          <div className="absolute top-4 left-[16.6%] text-[0.6rem] text-critRed -translate-x-1/2">JAM</div>
          <div className="absolute top-4 left-[30%] text-[0.6rem] text-warnOrange -translate-x-1/2">SCAN</div>
          <div className="absolute top-4 left-[43.3%] text-[0.6rem] text-succGreen -translate-x-1/2">LOCK</div>
        </div>

        {/* Jump Buttons */}
        <div className="flex gap-2">
          <button onClick={() => jumpTo(100)} className="px-3 py-1 rounded bg-bgMain border border-critRed/50 text-critRed hover:bg-critRed hover:text-white transition-colors text-xs flex items-center gap-1">
            <AlertTriangle size={14} /> T=100
          </button>
          <button onClick={() => jumpTo(180)} className="px-3 py-1 rounded bg-bgMain border border-warnOrange/50 text-warnOrange hover:bg-warnOrange hover:text-white transition-colors text-xs flex items-center gap-1">
            <ScanLine size={14} /> T=180
          </button>
          <button onClick={() => jumpTo(260)} className="px-3 py-1 rounded bg-bgMain border border-succGreen/50 text-succGreen hover:bg-succGreen hover:text-white transition-colors text-xs flex items-center gap-1">
            <CheckCircle size={14} /> T=260
          </button>
        </div>
      </div>
    </div>
  );
}
