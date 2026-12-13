import type { Metadata, Viewport } from "next";
import "@fontsource-variable/readex-pro";
import "./globals.css";
import { FlowProvider } from "@/lib/flow";

export const metadata: Metadata = {
  title: "Fabrika AI · فابريكا",
  description: "صوّر ضرر عربيتك وخد تقدير واضح: نوع الضرر، وطريقة التصليح، والتكلفة التقريبية، وهل هتفضل فابريكا.",
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0F1115",
};

// Picks the lighting before the first paint: the user's last choice, else day or night by the clock.
const themeScript = `(function(){try{var t=localStorage.getItem('fabrika.theme');var l=localStorage.getItem('fabrika.lang');if(t!=='dark'&&t!=='light'){var h=new Date().getHours();t=h>=6&&h<18?'light':'dark'}document.documentElement.dataset.theme=t;if(l==='en'){document.documentElement.lang='en';document.documentElement.dir='ltr'}}catch(e){document.documentElement.dataset.theme='dark'}})();`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl" data-theme="dark" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <FlowProvider>{children}</FlowProvider>
      </body>
    </html>
  );
}
