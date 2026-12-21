import type { Metadata } from "next";
import { DataProvider } from "@/components/provider";
import { Footer, Nav } from "@/components/nav";
import { SpaceMotion } from "@/components/space-motion";
import "./globals.css";
import "./midnight.css";
import "./motion.css";
const previewTitle = "Atlas — Exoplanet Habitability Analysis";
const description = "Explore 6,488 exoplanets through NASA data, unsupervised machine learning, and interactive planetary analytics.";
const previewImage = {
  url: "/atlas-preview.jpg",
  width: 1200,
  height: 627,
  alt: "Atlas wordmark against a midnight-blue starfield with a distant Earth",
};

export const metadata: Metadata = {
  metadataBase: new URL("https://atlas-plum-six.vercel.app"),
  title: {default: "Atlas | Exoplanet Observatory", template: "%s | Atlas"},
  description,
  openGraph: {
    type: "website",
    url: "/",
    siteName: "Atlas",
    title: previewTitle,
    description,
    images: [previewImage],
  },
  twitter: {
    card: "summary_large_image",
    title: previewTitle,
    description,
    images: [previewImage.url],
  },
};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body><SpaceMotion/><DataProvider><a className="skip-link" href="#main">Skip to content</a><Nav/><main id="main">{children}</main><Footer/></DataProvider></body></html>}
