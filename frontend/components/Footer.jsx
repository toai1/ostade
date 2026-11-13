'use client'

import Link from 'next/link'
import { Scale, ShieldCheck, ArrowUp } from 'lucide-react'
import { motion } from 'framer-motion'

export default function Footer() {
  const scrollToTop = () => window.scrollTo({ top: 0, behavior: 'smooth' })

  return (
    <footer className="bg-primary-950 text-white relative overflow-hidden">
      <div className="absolute top-0 inset-x-0 h-px bg-gradient-to-r from-transparent via-accent-500/60 to-transparent" />
      <div className="container mx-auto px-4 py-14">
        <div className="grid md:grid-cols-4 gap-8">
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-10 h-10 rounded-xl bg-primary-800 flex items-center justify-center">
                <Scale className="w-5 h-5 text-accent-400" />
              </div>
              <span className="text-xl font-bold font-serif">Ostade</span>
            </div>
            <p className="text-primary-300 leading-relaxed text-sm">
              The private network for lawyers. Legal posts, professional profiles, and a FileManager that keeps your
              documents on your own machine.
            </p>
          </div>

          <div>
            <h4 className="font-semibold mb-4 text-white">Network</h4>
            <ul className="space-y-3 text-sm">
              {[
                { href: '/feed', label: 'Legal feed' },
                { href: '/directory', label: 'Lawyer directory' },
                { href: '/dashboard', label: 'Your workspace' },
              ].map((item) => (
                <li key={item.href}>
                  <Link href={item.href} className="text-primary-300 hover:text-white transition-colors">{item.label}</Link>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h4 className="font-semibold mb-4 text-white">FileManager</h4>
            <ul className="space-y-3 text-sm text-primary-300">
              <li>PDF, Word &amp; image tools</li>
              <li>Arabic &amp; 30+ language OCR</li>
              <li>Files stored on this device</li>
              <li>Per-lawyer, isolated folders</li>
            </ul>
          </div>

          <div>
            <h4 className="font-semibold mb-4 text-white">Privacy</h4>
            <div className="flex items-start gap-2 text-primary-300 text-sm leading-relaxed">
              <ShieldCheck className="w-4 h-4 text-accent-400 mt-0.5 shrink-0" />
              <p>Your documents never leave this computer. Ostade only stores your posts and profile.</p>
            </div>
          </div>
        </div>

        <div className="border-t border-primary-900 mt-12 pt-8 flex flex-col md:flex-row items-center justify-between gap-4">
          <p className="text-primary-400 text-sm">© 2026 Ostade. A network for licensed lawyers.</p>
          <motion.button
            onClick={scrollToTop}
            whileHover={{ scale: 1.1, y: -2 }}
            whileTap={{ scale: 0.9 }}
            className="w-10 h-10 bg-primary-900 rounded-xl flex items-center justify-center hover:bg-primary-800 transition-colors"
            aria-label="Back to top"
          >
            <ArrowUp className="w-5 h-5 text-primary-300" />
          </motion.button>
        </div>
      </div>
    </footer>
  )
}
