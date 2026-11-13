import './globals.css'
import { Inter } from 'next/font/google'
import Navbar from '@/components/Navbar'
import Footer from '@/components/Footer'
import WelcomeSplash from '@/components/WelcomeSplash'
import DropGuard from '@/components/DropGuard'
import PwaRegister from '@/components/PwaRegister'
import { I18nProvider } from '@/lib/i18n'

const inter = Inter({ subsets: ['latin'] })

// Runs before the app hydrates so the first paint already uses the saved
// language and text direction (no flash of English / LTR for Arabic).
const langBootstrap = `
try {
  var stored = localStorage.getItem('mizan_lang');
  var lang = stored === 'fr' || stored === 'ar' || stored === 'en' ? stored : '';
  if (!lang) {
    var nav = (navigator.language || 'en').toLowerCase();
    lang = nav.indexOf('fr') === 0 ? 'fr' : nav.indexOf('ar') === 0 ? 'ar' : 'en';
  }
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
} catch (e) {}
`;

export const metadata = {
  title: 'Ostade — The private network for lawyers',
  description:
    'Ostade is a lawyers-only professional network: publish legal insight, build your practice profile, and manage your case files locally with the built-in FileManager.',
  manifest: '/manifest.webmanifest',
  applicationName: 'Ostade',
  icons: {
    icon: '/favicon.ico',
    apple: '/icon-192.png',
  },
  appleWebApp: {
    capable: true,
    statusBarStyle: 'default',
    title: 'Ostade',
  },
  formatDetection: { telephone: false },
}

export const viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
  themeColor: '#0c1524',
}

export default function RootLayout({ children }) {
  return (
    <html lang="en" dir="ltr" className="scroll-smooth" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: langBootstrap }} />
      </head>
      <body className={`${inter.className} antialiased`} suppressHydrationWarning>
        <I18nProvider>
          <WelcomeSplash />
          <DropGuard />
          <Navbar />
          <PwaRegister />
          <main className="min-h-screen">
            {children}
          </main>
          <Footer />
        </I18nProvider>
      </body>
    </html>
  )
}
