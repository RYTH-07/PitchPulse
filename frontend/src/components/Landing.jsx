import { motion } from "motion/react";
import { ChevronDown, Wind } from "lucide-react";

// "Get started" slides to the search box. A keyboard only pops up on devices with a precise pointer (not phones).
function goToSearch(event) {
  const target = document.getElementById("search");
  if (!target) return;
  event.preventDefault();
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  target.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  history.replaceState(null, "", "#search");
  if (window.matchMedia?.("(pointer: fine)").matches) {
    setTimeout(() => target.querySelector("input")?.focus({ preventScroll: true }), calm ? 0 : 600);
  }
}

// First screen: logo, name and one line. "Get started" (or scrolling down) leads to the search.
export function Landing() {
  return (
    <section
      id="top"
      className="relative flex min-h-[calc(100svh-4rem)] flex-col items-center justify-center px-6 pb-24 text-center"
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{ background: "radial-gradient(ellipse 60% 50% at 50% 40%, rgba(52,211,153,0.16), transparent 70%)" }}
      />

      <div className="relative flex flex-col items-center">
        <div className="relative grid size-24 place-items-center">
          <motion.span
            aria-hidden="true"
            className="absolute inset-0 rounded-3xl border border-emerald-400/40"
            animate={{ scale: [1, 1.6], opacity: [0.5, 0] }}
            transition={{ duration: 2.4, repeat: Infinity, ease: "easeOut" }}
          />
          <motion.span
            aria-hidden="true"
            className="absolute inset-0 rounded-3xl border border-emerald-400/30"
            animate={{ scale: [1, 1.6], opacity: [0.4, 0] }}
            transition={{ duration: 2.4, repeat: Infinity, ease: "easeOut", delay: 1.2 }}
          />
          <motion.div
            initial={{ scale: 0.6, opacity: 0, rotate: -12 }}
            animate={{ scale: 1, opacity: 1, rotate: 0 }}
            transition={{ type: "spring", stiffness: 160, damping: 14 }}
            className="relative grid size-24 place-items-center rounded-3xl border border-emerald-400/30 bg-gradient-to-br from-emerald-500/25 to-emerald-900/30 shadow-[0_0_48px_rgba(52,211,153,0.35)]"
          >
            <Wind className="size-12 text-emerald-300" strokeWidth={1.75} />
          </motion.div>
        </div>

        <motion.h1
          initial={{ y: 14, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.2, duration: 0.6, ease: "easeOut" }}
          className="mt-6 text-5xl font-bold tracking-tight sm:text-7xl"
        >
          Pitch<span className="text-emerald-400">Pulse</span>
        </motion.h1>

        <motion.p
          initial={{ y: 10, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.4, duration: 0.6, ease: "easeOut" }}
          className="mt-3 max-w-xs text-balance text-base text-muted-foreground sm:max-w-md sm:text-xl"
        >
          Know the air before you play.
        </motion.p>

        <motion.a
          href="#search"
          onClick={goToSearch}
          initial={{ y: 10, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.6, duration: 0.6, ease: "easeOut" }}
          className="mt-8 inline-flex h-12 items-center gap-2 rounded-full bg-primary px-7 text-base font-semibold text-primary-foreground shadow-[0_0_28px_rgba(52,211,153,0.25)] transition hover:brightness-110 focus-visible:outline-2 focus-visible:outline-offset-2"
        >
          Get started
          <ChevronDown className="size-4" />
        </motion.a>
      </div>

      <a href="#search" onClick={goToSearch} aria-label="Scroll down to search" className="absolute bottom-8 text-muted-foreground">
        <motion.span
          className="block"
          animate={{ y: [0, 8, 0] }}
          transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
        >
          <ChevronDown className="size-7" />
        </motion.span>
      </a>
    </section>
  );
}
