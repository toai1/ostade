'use client'

import Link from 'next/link'
import {
  Scale, Users, FileStack, Lock, ArrowRight, ShieldCheck, Newspaper,
  MessageSquare, BadgeCheck, MonitorSmartphone, Sparkles, FolderLock
} from 'lucide-react'
import { motion } from 'framer-motion'

const fadeInUp = {
  hidden: { opacity: 0, y: 30 },
  visible: (i = 0) => ({ opacity: 1, y: 0, transition: { duration: 0.6, delay: i * 0.08, ease: 'easeOut' } }),
}

const PILLARS = [
  {
    icon: Newspaper,
    title: 'A feed that is only law',
    body: 'No client photos, no noise. Lawyers publish case notes, rulings, contract points and questions — and colleagues respond with comments and endorsements.',
  },
  {
    icon: BadgeCheck,
    title: 'A profile that carries your practice',
    body: 'Your bar number, jurisdiction and practice areas sit on a page of your own, next to everything you have published. Find colleagues by practice area or jurisdiction.',
  },
  {
    icon: FolderLock,
    title: 'FileManager on your own machine',
    body: 'Merge, split, compress, convert and OCR Arabic documents — then keep the results in a library stored on this device, in a folder only your account can open.',
  },
]

const FEATURES = [
  { icon: Newspaper, title: 'Legal posts only', text: 'Posts carry a legal category — case law, contract, court practice, opinion — so the feed stays professional.' },
  { icon: MessageSquare, title: 'Comments & endorsements', text: 'Discuss a ruling with colleagues and mark the posts you find useful.' },
  { icon: Users, title: 'Directory of lawyers', text: 'Search by name, practice area, city or jurisdiction to find the right colleague.' },
  { icon: FileStack, title: 'Eight document tools', text: 'PDF to Word, Word to PDF, merge, split, compress, PDF to images, images to PDF, and OCR.' },
  { icon: ShieldCheck, title: 'Local by design', text: 'Your documents are written to disk on this machine, not uploaded to a server.' },
  { icon: MonitorSmartphone, title: 'Works in the desktop app', text: 'Ostade runs as a local application with the entire document engine bundled inside.' },
]

const STEPS = [
  { n: '01', title: 'Register with your bar number', text: 'Ostade is closed to the public. Every account is tied to a bar registration and a jurisdiction.' },
  { n: '02', title: 'Publish and discuss legal work', text: 'Write posts, comment on rulings, build a profile that shows your practice areas.' },
  { n: '03', title: 'Manage case files locally', text: 'Open FileManager, convert documents with the built-in engine, and keep the output in your own library.' },
]

export default function Home() {
  return (
    <div className="bg-gradient-hero">
      <section className="relative py-20 md:py-28 overflow-hidden">
        <div className="absolute inset-0 bg-gradient-glow" />
        <div className="absolute top-1/4 left-1/5 w-72 h-72 bg-accent-300/20 rounded-full blur-3xl animate-float" />
        <div className="absolute bottom-1/4 right-1/5 w-96 h-96 bg-primary-300/20 rounded-full blur-3xl animate-float" style={{ animationDelay: '1.5s' }} />

        <motion.div className="container mx-auto px-4 relative z-10" initial="hidden" animate="visible" variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}>
          <div className="text-center max-w-4xl mx-auto">
            <motion.div
              variants={fadeInUp}
              className="inline-flex items-center gap-2 bg-white/70 text-primary-800 px-4 py-2 rounded-full mb-7 border border-primary-200/70 text-sm font-medium"
            >
              <Scale className="w-4 h-4 text-accent-600" />
              Lawyers only · verified by bar registration
            </motion.div>

            <motion.h1 variants={fadeInUp} className="text-4xl md:text-6xl font-serif font-bold text-primary-900 leading-[1.1] mb-6">
              The professional network
              <span className="block text-gradient">built for lawyers.</span>
            </motion.h1>

            <motion.p variants={fadeInUp} className="text-lg md:text-xl text-primary-600 max-w-2xl mx-auto mb-10 leading-relaxed">
              Ostade is a closed network where lawyers publish legal insight and build a profile that carries their
              practice — with a document <strong className="text-primary-800">FileManager that keeps every file on your own machine</strong>.
            </motion.p>

            <motion.div variants={fadeInUp} className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link href="/register" className="btn-primary flex items-center gap-2 text-base px-8 py-4">
                Join Ostade <ArrowRight className="w-5 h-5" />
              </Link>
              <Link href="/login" className="btn-secondary flex items-center gap-2 text-base px-8 py-4">
                Sign in to your workspace
              </Link>
            </motion.div>

            <motion.div variants={fadeInUp} className="mt-14 grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-3xl mx-auto">
              {[
                { icon: ShieldCheck, label: 'Bar-verified members' },
                { icon: Newspaper, label: 'Legal posts only' },
                { icon: Lock, label: 'Files stay on this device' },
              ].map((item) => (
                <div key={item.label} className="flex items-center justify-center gap-2 bg-white/70 border border-primary-100 rounded-xl px-4 py-3 text-sm font-medium text-primary-700">
                  <item.icon className="w-4 h-4 text-accent-600" />
                  {item.label}
                </div>
              ))}
            </motion.div>
          </div>
        </motion.div>
      </section>

      <section className="py-20 bg-white">
        <div className="container mx-auto px-4">
          <div className="max-w-2xl mb-14">
            <h2 className="text-3xl md:text-4xl font-serif font-bold text-primary-900 mb-4">Three things a lawyer actually needs</h2>
            <p className="text-primary-600 text-lg">Reputation, colleagues, and documents. Ostade is built around those three — nothing else.</p>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {PILLARS.map((pillar, i) => (
              <motion.div
                key={pillar.title}
                initial={{ opacity: 0, y: 24 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1, duration: 0.5 }}
                className="card card-hover border border-primary-100"
              >
                <div className="w-12 h-12 rounded-xl bg-primary-50 flex items-center justify-center mb-5">
                  <pillar.icon className="w-6 h-6 text-primary-700" />
                </div>
                <h3 className="text-lg font-semibold text-primary-900 mb-3">{pillar.title}</h3>
                <p className="text-primary-600 leading-relaxed text-sm">{pillar.body}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-20">
        <div className="container mx-auto px-4">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <h2 className="text-3xl md:text-4xl font-serif font-bold text-primary-900 mb-4">What you get on day one</h2>
            <p className="text-primary-600 text-lg">Everything below is part of this application — no integrations to configure.</p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map((feature, i) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.06, duration: 0.45 }}
                className="bg-white rounded-xl border border-primary-100 p-6 hover:border-accent-300 transition-colors"
              >
                <feature.icon className="w-5 h-5 text-accent-600 mb-3" />
                <h3 className="font-semibold text-primary-900 mb-2">{feature.title}</h3>
                <p className="text-sm text-primary-600 leading-relaxed">{feature.text}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-20 bg-white border-y border-primary-100">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl md:text-4xl font-serif font-bold text-primary-900 mb-14 text-center">How Ostade works</h2>
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {STEPS.map((step, i) => (
              <motion.div
                key={step.n}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.12 }}
                className="relative"
              >
                <span className="text-5xl font-serif font-bold text-primary-100">{step.n}</span>
                <h3 className="text-lg font-semibold text-primary-900 mt-2 mb-2">{step.title}</h3>
                <p className="text-sm text-primary-600 leading-relaxed">{step.text}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-20">
        <div className="container mx-auto px-4">
          <div className="bg-primary-900 rounded-3xl px-8 py-14 text-center relative overflow-hidden">
            <div className="absolute top-0 right-0 w-72 h-72 bg-accent-500/10 rounded-full blur-3xl" />
            <Sparkles className="w-7 h-7 text-accent-400 mx-auto mb-5" />
            <h2 className="text-3xl md:text-4xl font-serif font-bold text-white mb-4">Open your practice on Ostade</h2>
            <p className="text-primary-300 max-w-xl mx-auto mb-8">
              Create your profile with your bar number, publish your first legal note, and bring your documents into a
              FileManager that never sends them anywhere.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link href="/register" className="bg-accent-500 hover:bg-accent-400 text-primary-950 px-8 py-4 rounded-lg font-semibold transition-colors flex items-center gap-2">
                Create your account <ArrowRight className="w-5 h-5" />
              </Link>
              <Link href="/directory" className="border border-primary-700 text-white px-8 py-4 rounded-lg font-medium hover:bg-primary-800 transition-colors">
                Browse the directory
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
