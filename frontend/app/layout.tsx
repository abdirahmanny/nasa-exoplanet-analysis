import type { Metadata } from "next";
import { DataProvider } from "@/components/provider";
import { Footer, Nav } from "@/components/nav";
import "./globals.css";
import "./midnight.css";
export const metadata:Metadata={title:{default:"Atlas | Exoplanet Observatory",template:"%s | Atlas"},description:"Explore confirmed exoplanets and Earth similarity using NASA's catalog."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body><DataProvider><a className="skip-link" href="#main">Skip to content</a><Nav/><main id="main">{children}</main><Footer/></DataProvider></body></html>}
