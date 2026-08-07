import React from 'react';
import HUD from './HUD';
import MissionMap from './MissionMap';
import Diagnostics from './Diagnostics';
import Timeline from './Timeline';

function App() {
  return (
    <div className="w-screen h-screen bg-bgMain relative overflow-hidden flex flex-col p-2">
      <HUD />
      
      <div className="flex-1 flex gap-2 pt-16 pb-20 relative z-10">
        <div className="w-[70%] h-full">
          <MissionMap />
        </div>
        
        <div className="w-[30%] h-full">
          <Diagnostics />
        </div>
      </div>
      
      <Timeline />
    </div>
  );
}

export default App;
