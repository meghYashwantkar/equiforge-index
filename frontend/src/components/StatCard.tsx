import React, { useState } from 'react';

interface StatCardProps {
  title: string;
  value: string;
  isPositive?: boolean;
  explanation: string;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  isPositive,
  explanation,
}) => {
  const [showTooltip, setShowTooltip] = useState(false);

  return (
    <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-3 flex flex-col justify-between relative group hover:border-[#3A3A3A] transition-colors">
      {/* Title & Help Question Mark */}
      <div className="flex items-center justify-between text-[12px] text-[#8A8A8A] mb-1">
        <span className="font-medium tracking-wide uppercase">{title}</span>
        <div
          className="relative flex items-center justify-center cursor-help"
          onMouseEnter={() => setShowTooltip(true)}
          onMouseLeave={() => setShowTooltip(false)}
        >
          <span className="w-4 h-4 rounded-full border border-[#3A3A3A] text-[#8A8A8A] flex items-center justify-center text-[10px] font-mono hover:text-[#FF9F1A] hover:border-[#FF9F1A] transition-colors">
            ?
          </span>

          {/* Plain English Tooltip */}
          {showTooltip && (
            <div className="absolute right-0 bottom-full mb-1 z-30 w-[240px] bg-[#1E1E1E] border border-[#3A3A3A] text-[#EDEDED] text-[11px] p-2 rounded-[2px] shadow-none pointer-events-none leading-relaxed">
              {explanation}
            </div>
          )}
        </div>
      </div>

      {/* Main Metric Value */}
      <div className="flex items-baseline justify-between mt-1">
        <span
          className={`font-mono text-[22px] font-semibold tracking-tight ${
            isPositive === true
              ? 'text-[#00D26A]'
              : isPositive === false
              ? 'text-[#FF3B30]'
              : 'text-[#EDEDED]'
          }`}
        >
          {value}
        </span>
      </div>
    </div>
  );
};

