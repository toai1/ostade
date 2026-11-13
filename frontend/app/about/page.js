import Image from 'next/image'
import Link from 'next/link'
import { Shield, Globe, Microscope, Users, ExternalLink } from 'lucide-react'

export default function AboutPage() {
  return (
    <main className="py-16 md:py-24 bg-background">
      <div className="container mx-auto px-4 max-w-7xl">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 text-primary/80 text-xs font-medium mb-6">
              <Shield className="h-4 w-4 text-primary" /> Introducing Ostade
            </span>
            <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-6">
              AI Legal Assistant
              <span className="text-accent">for Algerian Law</span>
            </h1>
            <p className="text-lg text-muted-foreground mb-8 max-w-xl">
              Ostade is an intelligent legal assistant designed specifically for Algerian law. Powered by advanced LLMs, it helps lawyers and clients get quick, accurate answers to legal questions based on official context, all while keeping your data private.
            </p>

            <div className="grid grid-cols-2 gap-4 mb-8">
              <div className="rounded-lg border bg-card border-border p-6 shadow-sm">
                <div className="h-12 w-12 rounded-xl bg-primary/5 flex items-center justify-center mb-4">
                  <Shield className="h-6 w-6 text-primary" />
                </div>
                <h3 className="font-bold text-lg mb-2">Private & Secure</h3>
                <p className="text-sm text-muted-foreground">
                  Your data stays on your device. The built-in local model runs entirely offline — no API keys needed for basic legal queries.
                </p>
              </div>

              <div className="rounded-lg border bg-card border-border p-6 shadow-sm">
                <div className="h-12 w-12 rounded-xl bg-primary/5 flex items-center justify-center mb-4">
                  <Globe className="h-6 w-6 text-primary" />
                </div>
                <h3 className="font-bold text-lg mb-2">Multilingual</h3>
                <p className="text-sm text-muted-foreground">
                  Understands Arabic (Darija), French, and English — even mixed languages.
                </p>
              </div>
            </div>

            <div>
              <h3 className="font-bold text-lg mb-4">Trusted by Lawyers</h3>
              <p className="text-sm text-muted-foreground mb-3">
                Integrated with the official Algerian legal database for grounded, accurate responses.
              </p>
              <div className="flex flex-wrap gap-2">
                <span className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary/5 text-primary/80 text-xs font-medium">
                  <Users className="h-3 w-3" /> 2,400+ users
                </span>
                <span className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary/5 text-primary/80 text-xs font-medium">
                  <ExternalLink className="h-3 w-3" /> Grounded citations
                </span>
              </div>
            </div>
          </div>

          <div className="relative">
            <Image
              src="/ostade-hero.png"
              alt="Ostade AI Legal Assistant"
              width={600}
              height={400}
              className="rounded-2xl object-cover shadow-2xl transform hover:scale-[101%] transition-transform"
            />
            <div className="absolute -bottom-4 -right-4 rounded-2xl bg-primary/5 p-4">
              <ExternalLink className="h-6 w-6 text-primary" />
              <span className="ml-2 text-sm font-medium">Download App</span>
            </div>
          </div>
        </div>

        {/* Download CTA Section */}
        <div className="mt-12 pt-12 border-t border-border max-w-2xl mx-auto">
          <div className="rounded-2xl bg-primary/5 p-8 text-center">
            <h3 className="text-2xl font-bold mb-4">Get Ostade</h3>
            <p className="text-muted-foreground mb-6">
              Download the app for your platform and access Ostade's legal AI assistant from anywhere.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Link href="/download" className="flex-1 bg-primary text-white px-6 py-3 rounded-md hover:bg-primary/90 transition-colors font-medium">
                Download App
              </Link>
              <a href="https://play.google.com/store/apps" target="_blank" rel="noopener" className="flex-1 bg-secondary text-white px-6 py-3 rounded-md hover:bg-secondary/90 transition-colors font-medium">
                Google Play
              </a>
            </div>
          </div>
        </div>
      </div>
    </main>
  )
}