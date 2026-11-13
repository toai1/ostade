import Image from 'next/image'
import Link from 'next/link'
import { Mail, Phone, Shield, Laptop, Users, Briefcase, ExternalLink } from 'lucide-react'

export default function DownloadPage() {
  return (
    <main className="py-16 md:py-24 bg-background">
      <div className="container mx-auto px-4 max-w-7xl">
        <div className="max-w-3xl mx-auto text-center mb-12">
          <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary/10 text-primary/80 text-sm font-medium mb-6">
            <Phone className="h-5 w-5" /> Multi-Platform Download
          </span>
          <h1 className="text-5xl md:text-6xl font-bold tracking-tight mb-4">Download Ostade</h1>
          <p className="text-lg text-muted-foreground mb-8">
            Get the native app for your platform and access Ostade's legal AI assistant from anywhere.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {/* Android */}
          <div className="rounded-2xl bg-card border border-border p-8 shadow-sm text-center transition-all hover:shadow-md hover:border-primary/20">
            <div className="h-16 w-16 rounded-2xl bg-primary/5 mx-auto flex items-center justify-center mb-6">
              <Phone className="h-8 w-8 text-primary" />
            </div>
            <h3 className="text-2xl font-bold mb-3">Android App</h3>
            <p className="text-muted-foreground mb-4">
              Native Android application for on-the-go legal assistance. Install via APK from your local server or Google Play.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Link href="/api/download-apk" className="flex-1 bg-primary text-white px-6 py-3 rounded-md hover:bg-primary/90 transition-colors font-medium">
                Download APK (1.2 MB)
              </Link>
              <a href="https://play.google.com/store/apps" target="_blank" rel="noopener" className="flex-1 bg-secondary text-white px-6 py-3 rounded-md hover:bg-secondary/90 transition-colors font-medium">
                Google Play
              </a>
            </div>
            <p className="text-xs text-muted-foreground mt-3">
              Requires: Backend running with BIND_HOST=0.0.0.0 on your machine's LAN IP
            </p>
          </div>

          {/* Windows */}
          <div className="rounded-2xl bg-card border border-border p-8 shadow-sm text-center transition-all hover:shadow-md hover:border-primary/20">
            <div className="h-16 w-16 rounded-2xl bg-primary/5 mx-auto flex items-center justify-center mb-6">
              <Laptop className="h-8 w-8 text-primary" />
            </div>
            <h3 className="text-2xl font-bold mb-3">Windows Desktop</h3>
            <p className="text-muted-foreground mb-4">
              Standalone Windows application for full-screen legal research on your computer.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <a href="/api/download-windows" className="flex-1 bg-primary text-white px-6 py-3 rounded-md hover:bg-primary/90 transition-colors font-medium">
                Download Windows (.exe)
              </a>
              <a href="/api/download-mac" className="flex-1 bg-secondary text-white px-6 py-3 rounded-md hover:bg-secondary/90 transition-colors font-medium">
                Download macOS (.dmg)
              </a>
            </div>
            <p className="text-xs text-muted-foreground mt-3">
              Works on Windows 10/11 and macOS 12+
            </p>
          </div>

          {/* Web App */}
          <div className="rounded-2xl bg-card border border-border p-8 shadow-sm text-center transition-all hover:shadow-md hover:border-primary/20">
            <div className="h-16 w-16 rounded-2xl bg-primary/5 mx-auto flex items-center justify-center mb-6">
              <Users className="h-8 w-8 text-primary" />
            </div>
            <h3 className="text-2xl font-bold mb-3">Web App</h3>
            <p className="text-muted-foreground mb-4">
              Instant access — no installation needed. Use Ostade directly from your browser.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <a href="https://ostade.app" target="_blank" rel="noopener" className="flex-1 bg-primary text-white px-6 py-3 rounded-md hover:bg-primary/90 transition-colors font-medium">
                Open in Browser
              </a>
              <a href="/about" className="flex-1 bg-secondary text-white px-6 py-3 rounded-md hover:bg-secondary/90 transition-colors font-medium">
                Learn More
              </a>
            </div>
            <p className="text-xs text-muted-foreground mt-3">
              Works on any device with a browser — iPhone, iPad, Android, Windows, macOS
            </p>
          </div>
        </div>

        <div className="mt-12 pt-12 border-t border-border max-w-2xl mx-auto">
          <h3 className="text-xl font-bold mb-4">Quick Setup for APK Installation</h3>
          <ol className="space-y-3 text-left text-sm max-w-xl mx-auto">
            <li>
              Find your machine's LAN IP: run `ipconfig` and look for IPv4 Address (e.g., 192.168.1.35)
            </li>
            <li>
              Update android/bridge.js: change baseUrl to your LAN IP (e.g., 192.168.1.35:9876)
            </li>
            <li>
              Run: npx cap sync from the frontend directory
            </li>
            <li>
              Open android/app/build/outputs/apk/debug/app-debug.apk to install on your device
            </li>
            <li>
              Make sure the backend is running: http://192.168.1.35:9876/api/agent/info
            </li>
          </ol>
        </div>
      </div>
    </main>
  )
}