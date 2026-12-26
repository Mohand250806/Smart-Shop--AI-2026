import { motion } from 'framer-motion';

export default function QuantumPlasmaOrb({ isTyping = false, size = 'default' }) {
  const dimensions =
    size === 'sm'
      ? { box: 'h-10 w-10', orb: 'h-8 w-8', ring1: 'h-10 w-10', ring2: 'h-9 w-9' }
      : size === 'lg'
      ? { box: 'h-24 w-24', orb: 'h-16 w-16', ring1: 'h-24 w-24', ring2: 'h-20 w-20' }
      : { box: 'h-14 w-14', orb: 'h-10 w-10', ring1: 'h-14 w-14', ring2: 'h-12 w-12' };

  return (
    <div className={`relative flex items-center justify-center ${dimensions.box}`}>
      {/* Outer Glow Halo */}
      <motion.div
        animate={{
          scale: isTyping ? [1, 1.25, 1] : [1, 1.1, 1],
          opacity: isTyping ? [0.4, 0.8, 0.4] : [0.25, 0.45, 0.25],
        }}
        transition={{
          duration: isTyping ? 1.8 : 3.5,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
        className="absolute inset-0 rounded-full bg-gradient-to-tr from-violet-600 via-cyan-500 to-emerald-400 blur-lg"
      />

      {/* Concentric Rotating Orbital Ring 1 */}
      <motion.div
        animate={{ rotate: 360 }}
        transition={{
          duration: isTyping ? 5 : 12,
          repeat: Infinity,
          ease: 'linear',
        }}
        className={`absolute rounded-full border border-violet-400/40 border-t-cyan-300 border-b-violet-500 ${dimensions.ring1}`}
      />

      {/* Concentric Counter-Rotating Ring 2 */}
      <motion.div
        animate={{ rotate: -360 }}
        transition={{
          duration: isTyping ? 7 : 16,
          repeat: Infinity,
          ease: 'linear',
        }}
        className={`absolute rounded-full border border-cyan-400/30 border-r-emerald-300 border-l-violet-400 ${dimensions.ring2}`}
      />

      {/* Central Plasma Core */}
      <motion.div
        animate={{
          scale: isTyping ? [0.95, 1.08, 0.95] : [1, 1.03, 1],
        }}
        transition={{
          duration: isTyping ? 1.2 : 2.4,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
        className={`relative z-10 rounded-full bg-gradient-to-tr from-violet-600 via-purple-500 to-cyan-400 shadow-lg shadow-violet-500/50 flex items-center justify-center ${dimensions.orb}`}
      >
        <div className="h-1/2 w-1/2 rounded-full bg-white/40 blur-[2px]" />
      </motion.div>
    </div>
  );
}
