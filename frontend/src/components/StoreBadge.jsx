import React from 'react';

export function getStoreDetails(storeName = '') {
  const s = (storeName || '').toLowerCase().trim();
  if (s.includes('flipkart')) {
    return {
      name: 'Flipkart',
      badgeBg: 'bg-[#FFE11B]',
      textColor: 'text-[#2874F0]',
      buttonBg: 'bg-[#FF6100] hover:bg-[#E05500] text-white',
      border: 'border-[#FFE11B]',
      icon: (
        <span className="font-black text-[10px] tracking-tighter text-[#2874F0]">
          fk
        </span>
      ),
    };
  }
  if (s.includes('amazon')) {
    return {
      name: 'Amazon',
      badgeBg: 'bg-[#232F3E]',
      textColor: 'text-[#FF9900]',
      buttonBg: 'bg-[#FF9900] hover:bg-[#E88B00] text-slate-950',
      border: 'border-[#232F3E]',
      icon: (
        <span className="font-bold text-[10px] tracking-tight text-[#FF9900]">
          a
        </span>
      ),
    };
  }
  if (s.includes('croma')) {
    return {
      name: 'Croma',
      badgeBg: 'bg-[#00E9BF]',
      textColor: 'text-slate-900',
      buttonBg: 'bg-[#128075] hover:bg-[#0E6A62] text-white',
      border: 'border-[#00E9BF]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-slate-900">
          cr
        </span>
      ),
    };
  }
  if (s.includes('reliance')) {
    return {
      name: 'Reliance Digital',
      badgeBg: 'bg-[#E42529]',
      textColor: 'text-white',
      buttonBg: 'bg-[#E42529] hover:bg-[#C91E22] text-white',
      border: 'border-[#E42529]',
      icon: (
        <span className="font-black text-[9px] tracking-tight text-white">
          RD
        </span>
      ),
    };
  }
  if (s.includes('vijay')) {
    return {
      name: 'Vijay Sales',
      badgeBg: 'bg-[#CE141B]',
      textColor: 'text-white',
      buttonBg: 'bg-[#CE141B] hover:bg-[#A90F15] text-white',
      border: 'border-[#CE141B]',
      icon: (
        <span className="font-black text-[9px] tracking-tight text-white">
          VS
        </span>
      ),
    };
  }
  if (s.includes('myntra')) {
    return {
      name: 'Myntra',
      badgeBg: 'bg-gradient-to-r from-[#FF3F6C] to-[#F16521]',
      textColor: 'text-white',
      buttonBg: 'bg-[#FF3F6C] hover:bg-[#E0355D] text-white',
      border: 'border-[#FF3F6C]',
      icon: (
        <span className="font-black text-[9px] tracking-tight text-white">
          M
        </span>
      ),
    };
  }
  if (s.includes('ajio')) {
    return {
      name: 'AJIO',
      badgeBg: 'bg-[#2C4152]',
      textColor: 'text-white',
      buttonBg: 'bg-[#2C4152] hover:bg-[#1E2D3A] text-white',
      border: 'border-[#2C4152]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-white">
          AJ
        </span>
      ),
    };
  }
  if (s.includes('meesho')) {
    return {
      name: 'Meesho',
      badgeBg: 'bg-[#9B2063]',
      textColor: 'text-white',
      buttonBg: 'bg-[#9B2063] hover:bg-[#7D194F] text-white',
      border: 'border-[#9B2063]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-white">
          m
        </span>
      ),
    };
  }
  if (s.includes('nykaa')) {
    return {
      name: 'Nykaa',
      badgeBg: 'bg-[#FC2779]',
      textColor: 'text-white',
      buttonBg: 'bg-[#FC2779] hover:bg-[#E01E68] text-white',
      border: 'border-[#FC2779]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-white">
          NY
        </span>
      ),
    };
  }
  if (s.includes('tata') || s.includes('cliq')) {
    return {
      name: 'Tata CLiQ',
      badgeBg: 'bg-[#1F1F1F]',
      textColor: 'text-[#E42529]',
      buttonBg: 'bg-[#1F1F1F] hover:bg-[#333333] text-white',
      border: 'border-[#333333]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-[#E42529]">
          TC
        </span>
      ),
    };
  }
  if (s.includes('jiomart') || s.includes('jio')) {
    return {
      name: 'JioMart',
      badgeBg: 'bg-[#0078AD]',
      textColor: 'text-white',
      buttonBg: 'bg-[#0078AD] hover:bg-[#00608A] text-white',
      border: 'border-[#0078AD]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-white">
          JM
        </span>
      ),
    };
  }
  if (s.includes('bigbasket') || s.includes('bb')) {
    return {
      name: 'BigBasket',
      badgeBg: 'bg-[#84C225]',
      textColor: 'text-slate-900',
      buttonBg: 'bg-[#84C225] hover:bg-[#72A820] text-slate-900',
      border: 'border-[#84C225]',
      icon: (
        <span className="font-black text-[9px] tracking-tight text-slate-900">
          bb
        </span>
      ),
    };
  }
  if (s.includes('zepto')) {
    return {
      name: 'Zepto',
      badgeBg: 'bg-[#4D148C]',
      textColor: 'text-white',
      buttonBg: 'bg-[#4D148C] hover:bg-[#3D1070] text-white',
      border: 'border-[#4D148C]',
      icon: (
        <span className="font-bold text-[9px] tracking-tight text-white">
          Z
        </span>
      ),
    };
  }
  if (s.includes('blinkit')) {
    return {
      name: 'Blinkit',
      badgeBg: 'bg-[#F8CB46]',
      textColor: 'text-[#0C831F]',
      buttonBg: 'bg-[#F8CB46] hover:bg-[#E6BA38] text-[#0C831F]',
      border: 'border-[#F8CB46]',
      icon: (
        <span className="font-bold text-[8px] tracking-tight text-[#0C831F]">
          bl
        </span>
      ),
    };
  }
  return {
    name: storeName || 'Online Store',
    badgeBg: 'bg-indigo-600',
    textColor: 'text-white',
    buttonBg: 'bg-indigo-600 hover:bg-indigo-700 text-white',
    border: 'border-indigo-600',
    icon: (
      <span className="font-bold text-[9px] tracking-tight text-white">
        {(storeName || 'ST').slice(0, 2).toUpperCase()}
      </span>
    ),
  };
}

export default function StoreBadge({ storeName, size = 'sm', showName = false }) {
  const details = getStoreDetails(storeName);

  if (size === 'icon-only') {
    return (
      <span
        className={`inline-flex items-center justify-center w-5 h-5 rounded-md ${details.badgeBg} shadow-2xs shrink-0 select-none`}
        title={details.name}
      >
        {details.icon}
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md font-sans text-xs font-semibold ${
        details.badgeBg
      } ${details.textColor} shadow-2xs border ${details.border} select-none`}
    >
      <span className="w-3.5 h-3.5 flex items-center justify-center">
        {details.icon}
      </span>
      {showName && <span className="font-bold">{details.name}</span>}
    </span>
  );
}
