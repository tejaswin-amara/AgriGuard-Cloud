#!/usr/bin/env python3
"""Audit web animation code (GSAP, Lenis, Motion, three.js, CSS, Tailwind) for reduced-motion and scroll conflicts."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, finding, report, rel  # noqa: E402

EXTS = {".js", ".jsx", ".ts", ".tsx", ".css", ".scss", ".vue", ".svelte", ".html", ".astro", ".mdx"}
GATE = re.compile(r"prefers-reduced-motion|useReducedMotion|reducedMotion|gsap\.matchMedia|motion-reduce:|motion-safe:", re.I)
LIBS = {
    "gsap": re.compile(r"from\s+['\"]gsap|require\(['\"]gsap|\bgsap\.(to|from|fromTo|timeline|registerPlugin)\b"),
    "lenis": re.compile(r"from\s+['\"](lenis|@studio-freight/lenis|lenis/react)|new\s+Lenis\b"),
    "motion": re.compile(r"from\s+['\"](framer-motion|motion/react|motion)['\"]"),
    "three": re.compile(r"from\s+['\"](three|@react-three/fiber)['\"]|\buseFrame\b"),
    "react-bits": re.compile(r"react-bits|reactbits", re.I),
}


def line_of(t, pos):
    return t.count("\n", 0, pos) + 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--fail-on", default="high", choices=("low", "medium", "high", "critical"))
    a = ap.parse_args()
    found, users, gated_any = {}, {}, False
    files = [(p, read(p)) for p in walk(a.path, max_depth=10, exts=EXTS)]
    for p, t in files:
        if GATE.search(t):
            gated_any = True
    out = []
    for p, t in files:
        name = rel(p, a.path)
        for lib, rx in LIBS.items():
            if rx.search(t):
                users.setdefault(lib, []).append(name)
                if lib in ("gsap", "motion") and not GATE.search(t):
                    out.append(finding("A001", "high" if not gated_any else "medium", name, None, f"{lib} animation without a reduced-motion gate in this file",
                                       'gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", ...) / useReducedMotion() / MotionConfig reducedMotion="user" (WCAG 2.3.3)'))
                if lib == "three" and re.search(r"requestAnimationFrame|useFrame", t) and not GATE.search(t):
                    out.append(finding("A007", "medium", name, None, "render loop without reduced-motion handling", "Pause or reduce the loop when prefers-reduced-motion: reduce"))
                if lib == "react-bits":
                    out.append(finding("A006", "low", name, None, "React Bits detected; license is MIT plus Commons Clause (verify LICENSE in the version you copy)", "Policy tier REVIEW: fine inside your own product, not for reselling the components"))
        if name.endswith((".css", ".scss")) and re.search(r"@keyframes|animation\s*:", t) and not re.search(r"prefers-reduced-motion", t):
            out.append(finding("A002", "medium", name, None, "CSS animation without a prefers-reduced-motion block", "@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } } or wrap in no-preference"))
        for m in re.finditer(r"(?<![\w:-])animate-(spin|pulse|bounce|ping)\b", t):
            window = t[max(0, m.start() - 20):m.start()]
            if "motion-safe:" not in window and "motion-reduce:" not in window:
                out.append(finding("A003", "medium", name, line_of(t, m.start()), f"bare {m.group(0)}", f"motion-safe:{m.group(0)} (or add motion-reduce:animate-none)"))
        if re.search(r"repeat:\s*-1|animation-iteration-count:\s*infinite|animation:[^;]*\binfinite\b", t):
            out.append(finding("A005", "low", name, None, "infinite animation; needs a pause/stop control if it runs longer than 5 s (WCAG 2.2.2)", "Provide a pause control or finite iterations"))
    if "lenis" in users:
        for p, t in files:
            name = rel(p, a.path)
            for m in re.finditer(r"addEventListener\(\s*['\"]scroll['\"]", t):
                out.append(finding("A004", "high", name, line_of(t, m.start()), "raw window scroll listener alongside Lenis (competing scroll source)", "Use lenis.on('scroll', fn) and a single rAF loop"))
            if re.search(r"scroll-behavior\s*:\s*smooth", t):
                out.append(finding("A004", "medium", name, None, "CSS scroll-behavior: smooth conflicts with Lenis", "Remove it; use Lenis's recommended html.lenis rules"))
        if "gsap" in users and not any("ScrollTrigger.update" in t for _, t in files):
            out.append(finding("A004", "medium", users["lenis"][0], None, "Lenis and GSAP both present, no ScrollTrigger.update bridge found", "lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0)"))
        if not gated_any:
            out.append(finding("A001", "high", users["lenis"][0], None, "Lenis smooth scrolling with no reduced-motion handling anywhere", "Disable Lenis (or set lerp: 1) when prefers-reduced-motion: reduce"))
    return report(out, a.format, f"motion audit ({len(files)} file(s); libs: {', '.join(sorted(users)) or 'none'})", a.fail_on)


if __name__ == "__main__":
    sys.exit(main())
