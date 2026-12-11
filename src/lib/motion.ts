/**
 * Animation configuration (Foundation — "Configure Framer Motion").
 *
 * Framer Motion was listed as a dependency but never imported anywhere, so the
 * library was shipped in the bundle without being configured or usable. This
 * module is the single place animation behaviour is defined, so screens compose
 * shared presets instead of inventing one-off durations and easings.
 *
 * Accessibility: the app wraps itself in `<MotionConfig reducedMotion="user">`
 * (see App.tsx), which makes Framer Motion honour the operating system's
 * "reduce motion" setting automatically — transform/opacity animations collapse
 * to instant state changes for users who have asked for that. Never bypass it
 * by animating with raw CSS transitions on large moving elements.
 */

import type { Transition, Variants } from 'framer-motion'

/**
 * Durations in seconds. Kept short: this is an operational tool used on phones
 * in the field, where slow transitions read as lag rather than polish.
 */
export const DURATION = {
  fast: 0.12,
  base: 0.2,
  slow: 0.32,
} as const

/** Standard easing — decelerating, which feels responsive for entrances. */
export const EASE_OUT = [0.16, 1, 0.3, 1] as const

export const TRANSITION: Record<'fast' | 'base' | 'slow', Transition> = {
  fast: { duration: DURATION.fast, ease: EASE_OUT },
  base: { duration: DURATION.base, ease: EASE_OUT },
  slow: { duration: DURATION.slow, ease: EASE_OUT },
}

/** Simple fade — safe default for content that should not shift layout. */
export const fadeVariants: Variants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: TRANSITION.base },
  exit: { opacity: 0, transition: TRANSITION.fast },
}

/** Fade with a small upward move. Use for cards and panels entering view. */
export const fadeUpVariants: Variants = {
  hidden: { opacity: 0, y: 8 },
  visible: { opacity: 1, y: 0, transition: TRANSITION.base },
  exit: { opacity: 0, y: 4, transition: TRANSITION.fast },
}

/** Dialog/sheet entrance. Slightly larger movement than inline content. */
export const overlayVariants: Variants = {
  hidden: { opacity: 0, scale: 0.98 },
  visible: { opacity: 1, scale: 1, transition: TRANSITION.base },
  exit: { opacity: 0, scale: 0.98, transition: TRANSITION.fast },
}

/**
 * Stagger a list's children.
 *
 * Keep `stagger` small and cap the effective list size at the call site — a
 * long staggered list makes the last row appear seconds late, which reads as
 * the page being broken rather than animated.
 */
export function staggerContainer(stagger = 0.04): Variants {
  return {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: { staggerChildren: stagger, delayChildren: 0 },
    },
  }
}
